from rest_framework.permissions import BasePermission


class IsCaretaker(BasePermission):
    """Only users with the CARETAKER role may use this endpoint."""

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == "CARETAKER"
        )
