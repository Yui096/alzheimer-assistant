
from rest_framework import generics
from rest_framework.permissions import AllowAny

from .serializers import CaretakerRegistrationSerializer


class CaretakerRegistrationView(generics.CreateAPIView):

    serializer_class = CaretakerRegistrationSerializer
    permission_classes = [AllowAny]


from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated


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
