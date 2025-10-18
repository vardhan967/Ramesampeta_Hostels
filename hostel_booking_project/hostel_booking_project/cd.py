# create_dummy_data.py

import os
import django
from django.db import transaction
from django.contrib.auth import get_user_model
from hostels.models import Hostel, Room, Bed
from authentication.models import UserProfile
from decimal import Decimal

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hostel_booking_project.settings')
django.setup()

# Get your custom User model
User = get_user_model()

print("--- Starting to create dummy data ---")

try:
    with transaction.atomic():
        # 1. Create or get a Warden user and their UserProfile
        warden_user, created = User.objects.get_or_create(
            email='warden@hostel.com',
            defaults={'username': 'warden'}
        )
        if created:
            warden_user.set_password('wardenpass')
            warden_user.save()
            print(f"Created new warden user: {warden_user.email}")
        else:
            print(f"Warden user already exists: {warden_user.email}")

        # Create or get the UserProfile for the warden
        warden_profile, created_profile = UserProfile.objects.get_or_create(
            user=warden_user,
            defaults={
                'name': 'Warden John',
                'phone_number': '1234567890',
                'address': 'Hostel Admin Office',
                'user_type': 'WARDEN',
            }
        )
        if created_profile:
            print(f"Created new warden profile for {warden_profile.name}")
        else:
            print(f"Warden profile already exists for {warden_profile.name}")

        # 2. Create a Hostel
        hostel, created = Hostel.objects.get_or_create(
            name='The Voyager Hostel',
            defaults={
                'address': '123 Traveler Street',
                'description': 'A friendly place for globetrotters.',
                'contact_email': 'contact@voyagerhostel.com',
                'contact_phone': '987-654-3210',
                'images': ['https://images.unsplash.com/photo-1549488344-9336336a54ef'],
                'amenities': ['Wi-Fi', 'Laundry', 'Common Area'],
                'features': ['Breakfast included', '24/7 reception'],
                'warden': warden_user,
            }
        )
        if created:
            print(f"Created new hostel: {hostel.name}")
        else:
            print(f"Hostel already exists: {hostel.name}")

        # 3. Create Rooms and Beds for the Hostel
        print("Creating rooms and beds...")

        private_room, created_room = Room.objects.get_or_create(
            hostel=hostel,
            room_type='PRIVATE',
            capacity=2,
            defaults={
                'price_per_night': Decimal('50.00'),
                'monthly_rent': Decimal('1200.00'),
            }
        )
        if created_room:
            print(f"- Created private room for {hostel.name}")
        Bed.objects.get_or_create(room=private_room, bed_number=1)
        Bed.objects.get_or_create(room=private_room, bed_number=2)

        dorm_room, created_room = Room.objects.get_or_create(
            hostel=hostel,
            room_type='DORM',
            capacity=8,
            defaults={
                'price_per_night': Decimal('20.00'),
                'monthly_rent': Decimal('450.00'),
            }
        )
        if created_room:
            print(f"- Created dorm room for {hostel.name}")
        for bed_num in range(1, 9):
            Bed.objects.get_or_create(room=dorm_room, bed_number=bed_num)
            
        print("--- Dummy data creation complete ---")

except Exception as e:
    print(f"An error occurred: {e}")
    # You can choose to raise the error for debugging
    # raise e