"""Stage 3 API tests: patient creation/linking, known people, memories.
RAG tests: memory assistant access rules and retrieval.

Run with a throwaway SQLite DB so the Supabase database is untouched:
    DATABASE_URL=sqlite:////tmp/alzheimertest.sqlite3 python manage.py test core
"""

from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase

from .models import User, PatientProfile, MemoryDocument, KnownPerson
from .rag import GroqNotConfigured, answer_question, retrieve_memories


class _FakeMessage:
    def __init__(self, content):
        self.content = content


class _FakeChoice:
    def __init__(self, content):
        self.message = _FakeMessage(content)


class _FakeCompletion:
    def __init__(self, content):
        self.choices = [_FakeChoice(content)]


class _FakeCompletions:
    def __init__(self, test_case):
        self.test_case = test_case

    def create(self, **kwargs):
        self.test_case.captured_messages = kwargs["messages"]
        self.test_case.captured_model = kwargs["model"]
        return _FakeCompletion("Rohan is your son. He visits every Sunday.")


class _FakeChat:
    def __init__(self, test_case):
        self.completions = _FakeCompletions(test_case)


class _FakeGroqClient:
    def __init__(self, test_case):
        self.chat = _FakeChat(test_case)


def _tiny_gif():
    return SimpleUploadedFile(
        "photo.gif",
        b"\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00"
        b"\x00\x00\x00\xff\xff\xff\x21\xf9\x04\x01\x00\x00\x00\x00"
        b"\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02\x4c\x01\x00\x3b",
        content_type="image/gif",
    )


class Stage3FlowTests(APITestCase):

    def setUp(self):
        self.caretaker = User.objects.create_user(
            username="caretaker1", email="c1@example.com",
            password="password123", role=User.Role.CARETAKER,
        )
        self.client.force_authenticate(user=self.caretaker)

    def _create_patient(self, username="patient1"):
        response = self.client.post("/api/patients/", {
            "username": username,
            "first_name": "Asha",
            "last_name": "Sharma",
            "email": f"{username}@example.com",
            "password": "password123",
            "date_of_birth": "1955-04-12",
            "notes": "Loves gardening.",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        return response.data

    def test_caretaker_creates_patient_and_link_is_auto_created(self):
        data = self._create_patient()
        self.assertEqual(data["user"]["username"], "patient1")
        self.assertEqual(data["user"]["role"], "PATIENT")
        self.assertEqual(data["date_of_birth"], "1955-04-12")

        profile = PatientProfile.objects.get(pk=data["id"])
        self.assertTrue(
            profile.caretakers.filter(caretaker=self.caretaker).exists()
        )

        # Patient appears in the caretaker's list.
        listed = self.client.get("/api/patients/")
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(len(listed.data), 1)

    def test_duplicate_patient_username_is_rejected(self):
        self._create_patient()
        response = self.client.post("/api/patients/", {
            "username": "patient1",
            "email": "other@example.com",
            "password": "password123",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patient_role_cannot_create_patients(self):
        patient_user = User.objects.create_user(
            username="somepatient", email="p@example.com",
            password="password123", role=User.Role.PATIENT,
        )
        self.client.force_authenticate(user=patient_user)
        response = self.client.post("/api/patients/", {
            "username": "patient2",
            "email": "p2@example.com",
            "password": "password123",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_link_existing_patient_and_reject_duplicate_link(self):
        other = User.objects.create_user(
            username="caretaker2", email="c2@example.com",
            password="password123", role=User.Role.CARETAKER,
        )
        patient_user = User.objects.create_user(
            username="shared", email="s@example.com",
            password="password123", role=User.Role.PATIENT,
        )
        profile = PatientProfile.objects.create(user=patient_user)

        response = self.client.post("/api/patients/link/", {
            "patient": profile.pk,
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

        duplicate = self.client.post("/api/patients/link/", {
            "patient": profile.pk,
        }, format="json")
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)

    def test_known_person_and_memory_for_my_patient(self):
        data = self._create_patient()
        profile_id = data["id"]

        person = self.client.post("/api/known-people/", {
            "patient": profile_id,
            "name": "Rohan Sharma",
            "relationship": "Son",
            "notes": "Visits every Sunday.",
            "photo": _tiny_gif(),
        }, format="multipart")
        self.assertEqual(person.status_code, status.HTTP_201_CREATED, person.data)
        self.assertEqual(person.data["name"], "Rohan Sharma")

        memory = self.client.post("/api/memories/", {
            "patient": profile_id,
            "title": "Wedding anniversary",
            "content": "Married in Pune in 1978.",
            "source_type": "TEXT",
        }, format="json")
        self.assertEqual(memory.status_code, status.HTTP_201_CREATED, memory.data)
        self.assertEqual(memory.data["created_by"], "caretaker1 (CARETAKER)")

        # Both are listed back.
        self.assertEqual(len(self.client.get("/api/known-people/").data), 1)
        self.assertEqual(len(self.client.get("/api/memories/").data), 1)

    def test_me_returns_patient_profile_id_for_patients(self):
        self._create_patient()
        patient_user = User.objects.get(username="patient1")
        self.client.force_authenticate(user=patient_user)
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["role"], "PATIENT")
        self.assertEqual(
            response.data["patient_profile_id"],
            PatientProfile.objects.get(user=patient_user).pk,
        )

    def test_cannot_add_known_person_for_unlinked_patient(self):
        patient_user = User.objects.create_user(
            username="stranger", email="st@example.com",
            password="password123", role=User.Role.PATIENT,
        )
        profile = PatientProfile.objects.create(user=patient_user)

        response = self.client.post("/api/known-people/", {
            "patient": profile.pk,
            "name": "Nobody",
            "relationship": "Friend",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class KnownPersonPhotoFailureTests(APITestCase):
    """Regression test for the live 500 on Add Person with a photo.

    Reproduced 2026-12-05: a real JPEG uploads fine on local disk
    (201), an invalid image is a 400, but a photo-storage failure
    (S3/boto3 on the live server) raised unhandled and became a 500
    with no message. The person must still be added, with a warning
    that the photo did not save.
    """

    def setUp(self):
        self.caretaker = User.objects.create_user(
            username="caretaker1", email="c1@example.com",
            password="password123", role=User.Role.CARETAKER,
        )
        self.client.force_authenticate(user=self.caretaker)
        response = self.client.post("/api/patients/", {
            "username": "patient1", "first_name": "Asha",
            "email": "p1@example.com", "password": "password123",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.profile_id = response.data["id"]

    def _real_jpeg(self):
        import io
        from PIL import Image

        img = Image.new("RGB", (1200, 1600), color=(180, 40, 40))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
        return buf.getvalue()

    def _post_person(self, photo_bytes, name="image.jpg"):
        return self.client.post("/api/known-people/", {
            "patient": self.profile_id,
            "name": "Raghunath", "relationship": "Father", "notes": "",
            "photo": SimpleUploadedFile(name, photo_bytes, content_type="image/jpeg"),
        }, format="multipart")

    def test_real_jpeg_photo_is_accepted(self):
        response = self._post_person(self._real_jpeg())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertTrue(response.data["photo"])

    def test_invalid_image_is_400_not_500(self):
        response = self._post_person(b"not an image at all, ftypheic....")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(KnownPerson.objects.count(), 0)

    def test_storage_failure_still_adds_person_with_warning(self):
        with mock.patch(
            "django.core.files.storage.FileSystemStorage._save",
            side_effect=OSError("simulated storage failure"),
        ):
            response = self._post_person(self._real_jpeg())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertFalse(response.data["photo"])
        self.assertIn("photo could not be saved", response.data["photo_warning"])
        self.assertEqual(KnownPerson.objects.count(), 1)
        self.assertEqual(KnownPerson.objects.get().name, "Raghunath")


class RagTests(APITestCase):
    """Memory assistant: retrieval, grounding, and access rules."""

    def setUp(self):
        self.caretaker = User.objects.create_user(
            username="caretaker1", email="c1@example.com",
            password="password123", role=User.Role.CARETAKER,
        )
        self.patient_user = User.objects.create_user(
            username="patient1", email="p1@example.com",
            password="password123", role=User.Role.PATIENT,
        )
        self.profile = PatientProfile.objects.create(user=self.patient_user)
        self.profile.caretakers.create(caretaker=self.caretaker)
        MemoryDocument.objects.create(
            patient=self.profile, created_by=self.caretaker,
            title="Son Rohan", content="Rohan is my son. He visits every Sunday.",
        )
        MemoryDocument.objects.create(
            patient=self.profile, created_by=self.caretaker,
            title="Garden", content="I love growing tomatoes in my garden.",
        )
        KnownPerson.objects.create(
            patient=self.profile, name="Rohan Sharma", relationship="Son",
        )

    def test_retrieval_ranks_matching_memory_first(self):
        ranked = retrieve_memories(self.profile, "Who is my son Rohan?")
        self.assertEqual(len(ranked), 1)
        self.assertEqual(ranked[0][0].title, "Son Rohan")

    def test_answer_uses_retrieved_memories_and_lists_sources(self):
        result = answer_question(
            self.profile, "Who is my son?",
            client=_FakeGroqClient(self),
        )
        self.assertEqual(
            result["answer"], "Rohan is your son. He visits every Sunday."
        )
        self.assertEqual(result["sources"], ["Son Rohan"])
        # The memories were actually sent to the model as context.
        user_text = self.captured_messages[1]["content"]
        self.assertIn("Rohan is my son", user_text)
        self.assertIn("Rohan Sharma (Son)", user_text)
        self.assertEqual(self.captured_model, "openai/gpt-oss-120b")

    def test_no_memories_returns_i_dont_know_without_calling_groq(self):
        MemoryDocument.objects.all().delete()
        KnownPerson.objects.all().delete()
        result = answer_question(
            self.profile, "Who is my son?",
            client=_FakeGroqClient(self),
        )
        self.assertIn("don't know", result["answer"])
        self.assertEqual(result["sources"], [])

    def _ask(self, user, patient_id, question="Who is my son?"):
        self.client.force_authenticate(user=user)
        return self.client.post("/api/ask/", {
            "patient_id": patient_id, "question": question,
        }, format="json")

    def test_linked_caretaker_can_ask(self):
        with mock.patch("core.views.answer_question") as fake:
            fake.return_value = {"answer": "Rohan is your son.", "sources": ["Son Rohan"]}
            response = self._ask(self.caretaker, self.profile.pk)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["answer"], "Rohan is your son.")

    def test_patient_can_ask_about_themself(self):
        with mock.patch("core.views.answer_question") as fake:
            fake.return_value = {"answer": "Rohan is your son.", "sources": []}
            response = self._ask(self.patient_user, self.profile.pk)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_unlinked_caretaker_is_forbidden(self):
        other = User.objects.create_user(
            username="caretaker2", email="c2@example.com",
            password="password123", role=User.Role.CARETAKER,
        )
        response = self._ask(other, self.profile.pk)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_patient_cannot_ask_about_another_patient(self):
        other_patient = User.objects.create_user(
            username="patient2", email="p2@example.com",
            password="password123", role=User.Role.PATIENT,
        )
        response = self._ask(other_patient, self.profile.pk)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_missing_question_is_bad_request(self):
        response = self._ask(self.caretaker, self.profile.pk, question="  ")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_groq_key_returns_503(self):
        with mock.patch(
            "core.rag.get_groq_client",
            side_effect=GroqNotConfigured("GROQ_API_KEY is not set."),
        ):
            response = self._ask(self.caretaker, self.profile.pk)
        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

    def test_rejected_groq_key_says_so_plainly(self):
        class AuthenticationError(Exception):
            pass

        with mock.patch(
            "core.views.answer_question",
            side_effect=AuthenticationError("401"),
        ):
            response = self._ask(self.caretaker, self.profile.pk)
        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertIn("API key was rejected", response.data["detail"])

    def test_status_code_401_says_key_rejected_even_when_wrapped(self):
        # The Groq SDK sometimes surfaces a 401 as a generic APIStatusError
        # carrying status_code, not as AuthenticationError.
        class APIStatusError(Exception):
            def __init__(self, message, status_code):
                super().__init__(message)
                self.status_code = status_code

        with mock.patch(
            "core.views.answer_question",
            side_effect=APIStatusError("Error code: 401", 401),
        ):
            response = self._ask(self.caretaker, self.profile.pk)
        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertIn("API key was rejected", response.data["detail"])

    def test_rate_limit_in_message_text_says_busy(self):
        with mock.patch(
            "core.views.answer_question",
            side_effect=RuntimeError("Rate limit reached for model"),
        ):
            response = self._ask(self.caretaker, self.profile.pk)
        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertIn("busy right now", response.data["detail"])

    def test_unknown_groq_failure_stays_generic(self):
        with mock.patch(
            "core.views.answer_question",
            side_effect=RuntimeError("boom"),
        ):
            response = self._ask(self.caretaker, self.profile.pk)
        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertIn("unavailable right now", response.data["detail"])


class _FakeFaceLib:
    """Stand-in for the `face_recognition` module."""

    def __init__(self, distance=0.25, faces=1):
        self.distance = distance
        self.faces = faces

    def load_image_file(self, file):
        return f"image:{file}"

    def face_encodings(self, image):
        return [[0.1, 0.2, 0.3]] * self.faces

    def face_distance(self, known_encodings, unknown_encoding):
        return [self.distance]


class FaceRecognitionTests(APITestCase):
    """Who Is This?: matching logic and endpoint access rules."""

    def setUp(self):
        self.caretaker = User.objects.create_user(
            username="caretaker1", email="c1@example.com",
            password="password123", role=User.Role.CARETAKER,
        )
        self.patient_user = User.objects.create_user(
            username="patient1", email="p1@example.com",
            password="password123", role=User.Role.PATIENT,
        )
        self.profile = PatientProfile.objects.create(user=self.patient_user)
        self.profile.caretakers.create(caretaker=self.caretaker)
        self.person = KnownPerson.objects.create(
            patient=self.profile, name="Rohan Sharma",
            relationship="Son", photo=_tiny_gif(),
        )
        self.client.force_authenticate(user=self.caretaker)

    def test_match_returns_person_when_close_enough(self):
        from .face import recognize

        with mock.patch("core.face._load_library", return_value=_FakeFaceLib(distance=0.25)):
            result = recognize(self.profile, _tiny_gif())
        self.assertEqual(result["match"]["name"], "Rohan Sharma")
        self.assertEqual(result["match"]["relationship"], "Son")
        self.assertIn("Rohan Sharma", result["message"])

    def test_no_match_when_too_far(self):
        from .face import recognize

        with mock.patch("core.face._load_library", return_value=_FakeFaceLib(distance=0.9)):
            result = recognize(self.profile, _tiny_gif())
        self.assertIsNone(result["match"])
        self.assertIn("don't recognise", result["message"])

    def test_no_face_in_photo(self):
        from .face import recognize

        with mock.patch("core.face._load_library", return_value=_FakeFaceLib(faces=0)):
            result = recognize(self.profile, _tiny_gif())
        self.assertIsNone(result["match"])
        self.assertIn("No face found", result["message"])

    def _recognize(self, user, patient_id):
        self.client.force_authenticate(user=user)
        return self.client.post("/api/recognize/", {
            "patient_id": patient_id,
            "photo": _tiny_gif(),
        }, format="multipart")

    def test_linked_caretaker_can_recognize(self):
        with mock.patch("core.views.recognize") as fake:
            fake.return_value = {
                "match": {"name": "Rohan Sharma", "relationship": "Son"},
                "message": "This is Rohan Sharma, your Son.",
            }
            response = self._recognize(self.caretaker, self.profile.pk)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["match"]["name"], "Rohan Sharma")

    def test_patient_can_recognize_themself(self):
        with mock.patch("core.views.recognize") as fake:
            fake.return_value = {"match": None, "message": "I don't recognise this person yet."}
            response = self._recognize(self.patient_user, self.profile.pk)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_unlinked_caretaker_is_forbidden(self):
        other = User.objects.create_user(
            username="caretaker2", email="c2@example.com",
            password="password123", role=User.Role.CARETAKER,
        )
        response = self._recognize(other, self.profile.pk)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_missing_library_returns_503(self):
        from .face import FaceRecognitionNotAvailable

        with mock.patch(
            "core.face._load_library",
            side_effect=FaceRecognitionNotAvailable("not installed"),
        ):
            response = self._recognize(self.caretaker, self.profile.pk)
        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
