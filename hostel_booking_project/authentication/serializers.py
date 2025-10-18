# authentication/serializers.py

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.db import transaction

User = get_user_model()


class UserDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for detailed user information, including all fields for admin inspection.
    """
    class Meta:
        model = User
        fields = [
            'id', 'email', 'username', 'name', 'phone_number', 'address',
            'user_type', 'roll_no', 'college', 'warden_id', 'is_active',
            'is_staff', 'is_superuser', 'date_joined', 'last_login'
        ]
        read_only_fields = ['id', 'date_joined', 'last_login']


class UserRegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            'name',
            'email',
            'phone_number',
            'address',
            'password',
            'user_type',
            'roll_no',
            'college'
        )
        extra_kwargs = {
            'password': {'write_only': True},
            'roll_no': {'required': False},
            'college': {'required': False},
        }

    def validate(self, data):
        if data.get('user_type') == 'STUDENT':
            if not data.get('roll_no') or not data.get('college'):
                raise serializers.ValidationError({
                    'student_info': 'Roll number and college are required for students.'
                })
        return data

    @transaction.atomic
    def create(self, validated_data):
        password = validated_data.pop('password')
        email = validated_data.pop('email')

        user = User.objects.create_user(email=email, username=email, password=password, **validated_data)

        return user