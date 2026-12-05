from django.db import transaction
from rest_framework import serializers
from .models import (
    User,
    PatientProfile,
    CaretakerPatientLink,
    KnownPerson,
    MemoryDocument,
)


class CaretakerRegistrationSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        min_length=8
    )

    class Meta:
        model = User
        fields = [
            'username',
            'first_name',
            'last_name',
            'email',
            'password'
        ]

    def create(self, validated_data):

        user = User.objects.create_user(
            **validated_data,
            role=User.Role.CARETAKER
        )

        return user


class UserSummarySerializer(serializers.ModelSerializer):
    """Read-only summary of a user, used inside patient responses."""

    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email', 'role']


class PatientProfileSerializer(serializers.ModelSerializer):

    user = UserSummarySerializer(read_only=True)

    class Meta:
        model = PatientProfile
        fields = ['id', 'user', 'date_of_birth', 'notes', 'created_at']
        read_only_fields = ['id', 'created_at']


class PatientCreateSerializer(serializers.Serializer):
    """
    Creates a patient account (User with PATIENT role) together with
    its PatientProfile, and links it to the requesting caretaker.
    """

    username = serializers.CharField(max_length=150)
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, default='')

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("A user with this username already exists.")
        return value

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    @transaction.atomic
    def create(self, validated_data):
        caretaker = self.context['request'].user

        date_of_birth = validated_data.pop('date_of_birth', None)
        notes = validated_data.pop('notes', '')

        patient_user = User.objects.create_user(
            **validated_data,
            role=User.Role.PATIENT
        )

        profile = PatientProfile.objects.create(
            user=patient_user,
            date_of_birth=date_of_birth,
            notes=notes,
        )

        CaretakerPatientLink.objects.create(
            caretaker=caretaker,
            patient=profile,
        )

        return profile

    def to_representation(self, instance):
        return PatientProfileSerializer(instance, context=self.context).data


class CaretakerPatientLinkSerializer(serializers.ModelSerializer):

    patient = serializers.PrimaryKeyRelatedField(
        queryset=PatientProfile.objects.all()
    )

    class Meta:
        model = CaretakerPatientLink
        fields = ['id', 'caretaker', 'patient', 'created_at']
        read_only_fields = ['id', 'caretaker', 'created_at']

    def validate_patient(self, value):
        if value.user.role != User.Role.PATIENT:
            raise serializers.ValidationError(
                "Only a patient profile can be linked."
            )

        caretaker = self.context['request'].user
        if CaretakerPatientLink.objects.filter(
            caretaker=caretaker, patient=value
        ).exists():
            raise serializers.ValidationError(
                "This patient is already linked to you."
            )
        return value


def _caretaker_linked_patients(user):
    return PatientProfile.objects.filter(caretakers__caretaker=user)


class KnownPersonSerializer(serializers.ModelSerializer):

    class Meta:
        model = KnownPerson
        fields = [
            'id', 'patient', 'name', 'relationship',
            'photo', 'notes', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def validate_patient(self, value):
        user = self.context['request'].user
        if not _caretaker_linked_patients(user).filter(pk=value.pk).exists():
            raise serializers.ValidationError(
                "You can only add known people for your own patients."
            )
        return value


class MemoryDocumentSerializer(serializers.ModelSerializer):

    created_by = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = MemoryDocument
        fields = [
            'id', 'patient', 'created_by', 'title', 'content',
            'file', 'source_type', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']

    def validate_patient(self, value):
        user = self.context['request'].user
        if not _caretaker_linked_patients(user).filter(pk=value.pk).exists():
            raise serializers.ValidationError(
                "You can only add memories for your own patients."
            )
        return value
