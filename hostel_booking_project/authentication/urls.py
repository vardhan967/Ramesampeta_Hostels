# authentication/urls.py

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserRegistrationView, CustomAuthToken, UserDetailView, UserViewSet

router = DefaultRouter()
router.register(r'users', UserViewSet)

urlpatterns = [
    path('register/', UserRegistrationView.as_view(), name='user-register'),
    path('token/login/', CustomAuthToken.as_view(), name='token-login'),
    path('users/me/', UserDetailView.as_view(), name='user-detail'),
    path('', include(router.urls)),
]