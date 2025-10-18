import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hostel_booking_project.settings')
django.setup()

from hostels.models import Booking
from django.contrib.auth import get_user_model

User = get_user_model()

print("=== DEBUGGING BOOKING PHONE NUMBER ===")

# Check total bookings
bookings = Booking.objects.all()
print(f"Total bookings: {bookings.count()}")

# Check first few bookings
for booking in bookings[:3]:
    user = booking.user
    print(f"Booking {booking.id}:")
    print(f"  User Email: {user.email}")
    print(f"  User Phone: {user.phone_number}")
    print(f"  User Name: {user.name}")
    print(f"  User Type: {user.user_type}")
    print("---")

# Check the specific user from admin panel
try:
    admin_user = User.objects.get(email='admin@example.com')
    print(f"Admin user phone: {admin_user.phone_number}")
    print(f"Admin user name: {admin_user.name}")
    
    # Check if admin has any bookings
    admin_bookings = Booking.objects.filter(user=admin_user)
    print(f"Admin bookings count: {admin_bookings.count()}")
    
except User.DoesNotExist:
    print("Admin user not found")

print("=== END DEBUG ===")