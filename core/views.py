from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response

from .models import PatientProfile, CaretakerPatientLink, KnownPerson, MemoryDocument
from .permissions import IsCaretaker
from .serializers import (
    CaretakerRegistrationSerializer,
    PatientProfileSerializer,
    PatientCreateSerializer,
    CaretakerPatientLinkSerializer,
    KnownPersonSerializer,
    MemoryDocumentSerializer,
)


class CaretakerRegistrationView(generics.CreateAPIView):

    serializer_class = CaretakerRegistrationSerializer
    permission_classes = [AllowAny]


class CurrentUserView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        return Response({
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "message": "Authentication successful!"
        })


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
