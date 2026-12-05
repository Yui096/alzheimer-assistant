
from django.db import models
from django.conf import settings
from django.contrib.auth.models import AbstractUser


# 1. USER MODEL
class User(AbstractUser):

    class Role(models.TextChoices):
        CARETAKER = "CARETAKER", "Caretaker"
        PATIENT = "PATIENT", "Patient"

    email = models.EmailField(unique=True)

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.PATIENT
    )

    def __str__(self):
        return f"{self.username} ({self.role})"


# 2. PATIENT PROFILE
class PatientProfile(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="patient_profile"
    )

    date_of_birth = models.DateField(
        null=True,
        blank=True
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username


# 3. CARETAKER-PATIENT LINK
class CaretakerPatientLink(models.Model):

    caretaker = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cared_patients"
    )

    patient = models.ForeignKey(
        PatientProfile,
        on_delete=models.CASCADE,
        related_name="caretakers"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["caretaker", "patient"],
                name="unique_caretaker_patient"
            )
        ]

    def __str__(self):
        return f"{self.caretaker} -> {self.patient}"


# 4. KNOWN PERSON
class KnownPerson(models.Model):

    patient = models.ForeignKey(
        PatientProfile,
        on_delete=models.CASCADE,
        related_name="known_people"
    )

    name = models.CharField(max_length=100)

    relationship = models.CharField(max_length=100)

    photo = models.ImageField(
        upload_to="known_people/",
        null=True,
        blank=True
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


# 5. MEMORY DOCUMENT
class MemoryDocument(models.Model):

    class SourceType(models.TextChoices):
        TEXT = "TEXT", "Text"
        FILE = "FILE", "File"

    patient = models.ForeignKey(
        PatientProfile,
        on_delete=models.CASCADE,
        related_name="memories"
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_memories"
    )

    title = models.CharField(max_length=255)

    content = models.TextField(blank=True)

    file = models.FileField(
        upload_to="memories/",
        null=True,
        blank=True
    )

    source_type = models.CharField(
        max_length=10,
        choices=SourceType.choices,
        default=SourceType.TEXT
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title
