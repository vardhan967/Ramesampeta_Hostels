# authentication/views.py

from rest_framework import generics, status, viewsets
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.authtoken.models import Token
from django.contrib.auth import get_user_model
from rest_framework.exceptions import PermissionDenied

from .serializers import UserRegistrationSerializer, UserDetailSerializer

User = get_user_model()


class UserDetailView(generics.RetrieveAPIView):
    """Return the currently authenticated user's details."""
    permission_classes = [IsAuthenticated]
    serializer_class = UserDetailSerializer

    def get(self, request, *args, **kwargs):
        user = request.user
        data = {
            'id': user.pk,
            'email': user.email,
            'username': getattr(user, 'username', ''),
            'profile': {
                'name': getattr(user, 'name', None),
                'phone_number': getattr(user, 'phone_number', None),
                'address': getattr(user, 'address', None),
                'user_type': getattr(user, 'user_type', None),
                'roll_no': getattr(user, 'roll_no', None),
                'college': getattr(user, 'college', None),
            }
        }
        return Response(data)

class CustomAuthToken(ObtainAuthToken):
    permission_classes = [AllowAny]
    def post(self, request, *args, **kwargs):
        """Allow login via username OR email."""
        from django.contrib.auth import authenticate

        data = request.data or {}
        identifier = data.get('username') or data.get('email')
        password = data.get('password')

        user = None
        if identifier and password:
            # First try default auth with the provided identifier
            user = authenticate(request, username=identifier, password=password)

            if not user:
                # If not found, try resolving by email to username
                try:
                    u = User.objects.get(email=identifier)
                    username = getattr(u, 'username', u.email)
                    user = authenticate(request, username=username, password=password)
                except User.DoesNotExist:
                    user = None

        if not user:
            return Response({'detail': 'Invalid credentials'}, status=status.HTTP_400_BAD_REQUEST)

        token, created = Token.objects.get_or_create(user=user)
        return Response({
            'token': token.key,
            'user_id': user.pk,
            'email': user.email
        })

class UserRegistrationView(generics.CreateAPIView):
    serializer_class = UserRegistrationSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        return Response({
            "user": {
                "id": user.pk,
                "email": user.email,
                "name": user.name,
                "user_type": user.user_type,
            },
            "message": "User registered successfully."
        }, status=status.HTTP_201_CREATED)


class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing users. Provides CRUD operations for admin and user profile management.
    """
    queryset = User.objects.all()
    serializer_class = UserDetailSerializer
    
    def get_permissions(self):
        """
        Instantiates and returns the list of permissions that this view requires.
        """
        if self.action in ['list', 'retrieve', 'update', 'partial_update']:
            # Allow authenticated users to view/update their own profile
            # Allow admin users to view/update any profile
            permission_classes = [IsAuthenticated]
        elif self.action in ['create']:
            # Allow anyone to create a user (registration)
            permission_classes = [AllowAny]
        elif self.action in ['destroy']:
            # Only admin can delete users
            permission_classes = [IsAdminUser]
        else:
            permission_classes = [IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """
        Filter queryset based on user permissions.
        Admins and wardens can see all users. Regular users can only see themselves.
        """
        user = self.request.user
        if user.is_staff or user.is_superuser or getattr(user, 'user_type', '').upper() == 'WARDEN':
            # Admins and wardens can see all users
            return User.objects.all()
        elif user.is_authenticated:
            # Regular users can only see themselves
            return User.objects.filter(id=user.id)
        else:
            return User.objects.none()
    
    def perform_update(self, serializer):
        """
        Ensure users can only update their own profile unless they are admin.
        """
        user = self.request.user
        instance = self.get_object()
        
        if not (user.is_staff or user.is_superuser) and user.id != instance.id:
            # Non-admin users can only update their own profile
            # Use DRF's PermissionDenied so the API returns a 403 response instead of raising a server error.
            raise PermissionDenied(detail="You can only update your own profile.")
        
        serializer.save()