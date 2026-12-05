
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    User,
    PatientProfile,
    CaretakerPatientLink,
    KnownPerson,
    MemoryDocument
)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("User Role", {"fields": ("role",)}),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ("User Role", {"fields": ("role",)}),
    )


admin.site.register(PatientProfile)
admin.site.register(CaretakerPatientLink)
admin.site.register(KnownPerson)
admin.site.register(MemoryDocument)
