
from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView
)

from .views import (
    CaretakerRegistrationView,
    CurrentUserView
)

urlpatterns = [
    path(
        'register/caretaker/',
        CaretakerRegistrationView.as_view()
    ),

    path(
        'login/',
        TokenObtainPairView.as_view()
    ),

    path(
        'token/refresh/',
        TokenRefreshView.as_view()
    ),

    path(
        'me/',
        CurrentUserView.as_view()
    ),
]
