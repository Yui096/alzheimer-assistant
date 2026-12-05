import logging

from django.db import transaction
from rest_framework import generics, status
from rest_framework.exceptions import APIException
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response

# S3 (boto3) is only needed in production; import it lazily so the
# backend still runs in environments without it installed.
try:
    from botocore.exceptions import BotoCoreError, ClientError
except ImportError:  # pragma: no cover - boto3 not installed
    BotoCoreError = ClientError = None

from .models import PatientProfile, CaretakerPatientLink, KnownPerson, MemoryDocument
from .permissions import IsCaretaker
from .face import FaceRecognitionNotAvailable, recognize
from .rag import GroqNotConfigured, answer_question

logger = logging.getLogger(__name__)

# Shown when a known person is saved without their photo because the
# photo storage (S3 in production) failed. The person is still added —
# losing the whole record over a photo upload was the reported bug.
PHOTO_WARNING = (
    "Person added, but the photo could not be saved — photo storage "
    "is unavailable right now. Remove and re-add them with a photo "
    "once storage is back, or the face recognition won't know them."
)

_STORAGE_ERROR_NAMES = {
    "ClientError",
    "NoCredentialsError",
    "PartialCredentialsError",
    "EndpointConnectionError",
    "ReadTimeoutError",
    "ConnectTimeoutError",
    "ProxyConnectionError",
    "ConnectionClosedError",
}


def _is_storage_error(exc):
    """True if `exc` came from saving an uploaded file (S3 / disk).

    Matched by type and by module/name, because boto3/urllib3 wrap
    storage failures in several different exception classes.
    """
    if isinstance(exc, OSError):
        return True
    if BotoCoreError is not None and isinstance(exc, BotoCoreError):
        return True
    if ClientError is not None and isinstance(exc, ClientError):
        return True
    module = type(exc).__module__ or ""
    if module.startswith(("botocore", "boto3", "urllib3", "requests")):
        return True
    return type(exc).__name__ in _STORAGE_ERROR_NAMES


def _groq_error_message(exc):
    """Turn a Groq client failure into a plain-language message.

    Matched three ways, most specific first, so the cause survives even
    when the SDK wraps the failure in a different exception class:
    class name, HTTP status code on the exception, then keywords in the
    exception text. Works without importing the groq package here.
    """
    key_rejected = (
        "The memory assistant's API key was rejected. "
        "Check GROQ_API_KEY in your .env file and restart the server."
    )
    rate_limited = (
        "The memory assistant is busy right now (too many requests). "
        "Please wait a minute and try again."
    )
    unreachable = (
        "Could not reach the memory assistant service. "
        "Check your internet connection and try again."
    )
    name = type(exc).__name__
    if name == "AuthenticationError":
        return key_rejected
    if name == "RateLimitError":
        return rate_limited
    if name in ("APIConnectionError", "APITimeoutError"):
        return unreachable

    status_code = getattr(exc, "status_code", None)
    if status_code == 401:
        return key_rejected
    if status_code == 429:
        return rate_limited
    if status_code in (400, 404):
        return (
            "The memory assistant got a bad request from the app "
            "(often a wrong model name). Ask your caretaker to check the "
            "Groq settings and restart the server."
        )
    if status_code in (500, 502, 503):
        return (
            "The memory assistant's service is having trouble right now. "
            "Please try again in a few minutes."
        )

    text = str(exc).lower()
    if "401" in text or "invalid api key" in text or "incorrect api key" in text:
        return key_rejected
    if "429" in text or "rate limit" in text or "quota" in text:
        return rate_limited
    if "timed out" in text or "timeout" in text or "connection" in text:
        return unreachable
    if "model" in text and ("not found" in text or "decommissioned" in text):
        return (
            "The memory assistant's AI model is no longer available. "
            "Ask your caretaker to update the model name and restart the server."
        )
    return "The memory assistant is unavailable right now. Please try again."


def get_accessible_profile(user, patient_id):
    """
    Return (profile, None) if the user may access this patient, else
    (None, error Response). Allowed: the patient's linked caretaker, or
    the patient themself.
    """
    try:
        profile = PatientProfile.objects.get(pk=patient_id)
    except (PatientProfile.DoesNotExist, ValueError, TypeError):
        return None, Response(
            {"detail": "Patient not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    is_own_profile = (
        user.role == "PATIENT"
        and getattr(user, "patient_profile", None) is not None
        and user.patient_profile.pk == profile.pk
    )
    is_linked_caretaker = (
        user.role == "CARETAKER"
        and CaretakerPatientLink.objects.filter(
            caretaker=user, patient=profile
        ).exists()
    )
    if not (is_own_profile or is_linked_caretaker):
        return None, Response(
            {"detail": "You do not have access to this patient."},
            status=status.HTTP_403_FORBIDDEN,
        )
    return profile, None
from .serializers import (
    CaretakerRegistrationSerializer,
    PatientProfileSerializer,
    PatientCreateSerializer,
    CaretakerPatientLinkSerializer,
    KnownPersonSerializer,
    MemoryDocumentSerializer,
)


class ApiRootView(APIView):
    """Landing page for the API root (/) — lists what this server offers."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            "project": "Smart Alzheimer's Patient Care System",
            "status": "running",
            "admin": "/admin/",
            "endpoints": {
                "register_caretaker": "POST /api/auth/register/caretaker/",
                "login": "POST /api/auth/login/",
                "refresh_token": "POST /api/auth/token/refresh/",
                "current_user": "GET /api/auth/me/",
                "patients": "GET/POST /api/patients/",
                "patient_detail": "GET /api/patients/<id>/",
                "link_patient": "POST /api/patients/link/",
                "known_people": "GET/POST /api/known-people/",
                "memories": "GET/POST /api/memories/",
            },
        })


class CaretakerRegistrationView(generics.CreateAPIView):

    serializer_class = CaretakerRegistrationSerializer
    permission_classes = [AllowAny]


class CurrentUserView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        data = {
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "message": "Authentication successful!"
        }

        # Patients need their profile id so the frontend can open their
        # home screen (Ask a Question / Who Is This?).
        profile = getattr(user, "patient_profile", None)
        if profile is not None:
            data["patient_profile_id"] = profile.pk

        return Response(data)


def _my_patients_queryset(user):
    """PatientProfiles linked to this caretaker."""
    return PatientProfile.objects.filter(
        caretakers__caretaker=user
    ).distinct()


class PatientListCreateView(generics.ListCreateAPIView):
    """List my patients / create a patient account (caretaker only)."""

    permission_classes = [IsCaretaker]

    def get_queryset(self):
        return _my_patients_queryset(self.request.user)

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return PatientCreateSerializer
        return PatientProfileSerializer


class PatientDetailView(generics.RetrieveAPIView):
    """One of my patients, by profile id."""

    permission_classes = [IsCaretaker]
    serializer_class = PatientProfileSerializer

    def get_queryset(self):
        return _my_patients_queryset(self.request.user)


class PatientLinkView(generics.CreateAPIView):
    """Link an existing patient profile to me (caretaker only)."""

    permission_classes = [IsCaretaker]
    serializer_class = CaretakerPatientLinkSerializer

    def perform_create(self, serializer):
        serializer.save(caretaker=self.request.user)


class _MyPatientsObjectMixin:
    """Restrict object access to the caretaker's own patients."""

    def get_queryset(self):
        return self.queryset.filter(
            patient__in=_my_patients_queryset(self.request.user)
        )


class KnownPersonListCreateView(_MyPatientsObjectMixin, generics.ListCreateAPIView):
    permission_classes = [IsCaretaker]
    serializer_class = KnownPersonSerializer
    queryset = KnownPerson.objects.all()

    def create(self, request, *args, **kwargs):
        try:
            # Own atomic block (savepoint): if the photo save fails
            # mid-insert, the rollback is contained here and the
            # retry below can still run DB queries. Without it, a
            # failed save leaves the surrounding transaction broken
            # (seen in tests, where the whole test runs in one atomic
            # block) and the retry dies with TransactionManagementError.
            with transaction.atomic():
                return super().create(request, *args, **kwargs)
        except Exception as exc:
            # Validation / permission errors already carry a proper
            # status (400/403) — let DRF handle them, don't rescue them.
            if isinstance(exc, APIException):
                raise
            # A photo was supplied but saving it failed (in production
            # that is an S3/boto3 error, which used to surface as an
            # unhandled 500 with no message). Don't lose the person
            # over it: save them without the photo and say so plainly.
            # The file save happens before the DB row is created, so
            # the retry below cannot create a duplicate.
            if not _is_storage_error(exc) or not request.FILES.get("photo"):
                raise
            logger.exception(
                "Known-person photo upload failed for patient %s; "
                "saving the person without a photo",
                request.data.get("patient"),
            )
            data = {
                key: value
                for key, value in request.data.items()
                if key != "photo"
            }
            serializer = self.get_serializer(data=data)
            serializer.is_valid(raise_exception=True)
            self.perform_create(serializer)
            headers = self.get_success_headers(serializer.data)
            body = dict(serializer.data)
            body["photo_warning"] = PHOTO_WARNING
            return Response(body, status=status.HTTP_201_CREATED, headers=headers)


class KnownPersonDetailView(_MyPatientsObjectMixin, generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsCaretaker]
    serializer_class = KnownPersonSerializer
    queryset = KnownPerson.objects.all()


class MemoryListCreateView(_MyPatientsObjectMixin, generics.ListCreateAPIView):
    permission_classes = [IsCaretaker]
    serializer_class = MemoryDocumentSerializer
    queryset = MemoryDocument.objects.all()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class MemoryDetailView(_MyPatientsObjectMixin, generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsCaretaker]
    serializer_class = MemoryDocumentSerializer
    queryset = MemoryDocument.objects.all()


class AskQuestionView(APIView):
    """
    POST /api/ask/ {"patient_id": <profile id>, "question": "..."}
    Answers from the patient's own memories via Groq (RAG).

    Allowed: the patient's linked caretaker, or the patient themself.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        patient_id = request.data.get("patient_id")
        question = (request.data.get("question") or "").strip()

        if not patient_id or not question:
            return Response(
                {"detail": "patient_id and question are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        profile, error = get_accessible_profile(request.user, patient_id)
        if error is not None:
            return error

        try:
            result = answer_question(profile, question)
        except GroqNotConfigured as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except Exception as exc:
            # Full traceback goes to the Django console so the real cause
            # can be diagnosed; the user sees a plain-language reason.
            logger.exception("Memory assistant failed for patient %s", profile.pk)
            return Response(
                {"detail": _groq_error_message(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(result)


class RecognizeView(APIView):
    """
    POST /api/recognize/ (multipart: patient_id, photo)
    Identifies the person in the photo among the patient's known people.

    Allowed: the patient's linked caretaker, or the patient themself.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        patient_id = request.data.get("patient_id")
        photo = request.FILES.get("photo")

        if not patient_id or not photo:
            return Response(
                {"detail": "patient_id and photo are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        profile, error = get_accessible_profile(request.user, patient_id)
        if error is not None:
            return error

        try:
            result = recognize(profile, photo)
        except FaceRecognitionNotAvailable as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except Exception:
            logger.exception("Face recognition failed for patient %s", profile.pk)
            return Response(
                {"detail": "Face recognition failed for this photo. Please try again."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(result)
