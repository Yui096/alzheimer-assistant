from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView
)

from .views import (
    CaretakerRegistrationView,
    CurrentUserView,
    PatientListCreateView,
    PatientDetailView,
    PatientLinkView,
    KnownPersonListCreateView,
    KnownPersonDetailView,
    MemoryListCreateView,
    MemoryDetailView,
    AskQuestionView,
    RecognizeView,
)

urlpatterns = [
    path(
        'auth/register/caretaker/',
        CaretakerRegistrationView.as_view()
    ),

    path(
        'auth/login/',
        TokenObtainPairView.as_view()
    ),

    path(
        'auth/token/refresh/',
        TokenRefreshView.as_view()
    ),

    path(
        'auth/me/',
        CurrentUserView.as_view()
    ),

    # Patients (caretaker only)
    path('patients/', PatientListCreateView.as_view()),
    path('patients/<int:pk>/', PatientDetailView.as_view()),
    path('patients/link/', PatientLinkView.as_view()),

    # Known people (caretaker only, scoped to own patients)
    path('known-people/', KnownPersonListCreateView.as_view()),
    path('known-people/<int:pk>/', KnownPersonDetailView.as_view()),

    # Memory documents (caretaker only, scoped to own patients)
    path('memories/', MemoryListCreateView.as_view()),
    path('memories/<int:pk>/', MemoryDetailView.as_view()),

    # Memory assistant (RAG) — caretaker or the patient themself
    path('ask/', AskQuestionView.as_view()),

    # Face recognition — caretaker or the patient themself
    path('recognize/', RecognizeView.as_view()),
]
