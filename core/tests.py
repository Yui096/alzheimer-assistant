"""Stage 3 API tests: patient creation/linking, known people, memories.

Run with a throwaway SQLite DB so the Supabase database is untouched:
    DATABASE_URL=sqlite:////tmp/alzheimertest.sqlite3 python manage.py test core
"""

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase

from .models import User, PatientProfile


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
