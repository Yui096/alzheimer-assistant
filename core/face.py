"""Face recognition ("Who Is This?") using the `face_recognition` library.

How it works: each known person has one photo. That photo is turned into
a 128-number face encoding (dlib). A new photo is encoded the same way and
compared against every known encoding; the closest match wins if it is
close enough (distance <= TOLERANCE, lower = more similar).

The heavy library is imported lazily inside `_load_library()` so Django
still starts (and the rest of the API still works) on a machine where it
is not installed yet — the endpoint then answers 503 with install help
instead of crashing.

Windows install note: `pip install face-recognition` needs CMake and a
C++ compiler (Visual Studio Build Tools). See README / project plan.
"""

TOLERANCE = 0.6


class FaceRecognitionNotAvailable(Exception):
    """The `face_recognition` package is not installed."""


def _load_library():
    try:
        import face_recognition
    except ImportError as exc:
        raise FaceRecognitionNotAvailable(
            "face_recognition is not installed. Run "
            "'pip install -r requirements.txt' (on Windows this also needs "
            "CMake and Visual Studio Build Tools)."
        ) from exc
    return face_recognition


def _encodings_for_person(person, face_recognition):
    """Face encodings from a known person's stored photo (0 or 1)."""
    if not person.photo:
        return []
    # Read through the storage API, not `.path`: on S3 (production)
    # there is no local file path and `.path` raises NotImplementedError.
    # `load_image_file` takes a file object (PIL opens it), so this
    # works for both local disk and S3 storage.
    with person.photo.open("rb") as f:
        image = face_recognition.load_image_file(f)
    return face_recognition.face_encodings(image)


def recognize(profile, image_file, tolerance=TOLERANCE):
    """
    Identify the person in `image_file` among the patient's known people.
    Returns {"match": {...} | None, "message": str}.
    """
    face_recognition = _load_library()

    unknown_image = face_recognition.load_image_file(image_file)
    unknown_encodings = face_recognition.face_encodings(unknown_image)
    if not unknown_encodings:
        return {
            "match": None,
            "message": (
                "No face found in the photo. "
                "Try again with the person's face clearly visible."
            ),
        }
    unknown = unknown_encodings[0]

    best = None
    best_distance = None
    for person in profile.known_people.exclude(photo__isnull=True).exclude(photo=""):
        for known_encoding in _encodings_for_person(person, face_recognition):
            distance = float(
                face_recognition.face_distance([known_encoding], unknown)[0]
            )
            if best_distance is None or distance < best_distance:
                best_distance = distance
                best = person

    if best is not None and best_distance <= tolerance:
        return {
            "match": {
                "known_person_id": best.pk,
                "name": best.name,
                "relationship": best.relationship,
                "notes": best.notes,
                "distance": round(best_distance, 3),
            },
            "message": f"This is {best.name}, your {best.relationship}.",
        }

    return {
        "match": None,
        "message": (
            "I don't recognise this person yet. "
            "Ask your caretaker to add their photo."
        ),
    }
