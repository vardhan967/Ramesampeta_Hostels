import os
import django
import json
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hostel_booking_project.settings')
django.setup()

from hostels.models import Booking
from hostels.serializers import BookingSerializer

print("=== TESTING BOOKING SERIALIZER ===")

# Get a booking
booking = Booking.objects.first()
if booking:
    print(f"Testing booking {booking.id}")
    print(f"User: {booking.user.email}")
    print(f"User phone from model: {booking.user.phone_number}")
    
    # Test the serializer
    serializer = BookingSerializer(booking)
    data = serializer.data
    
    print(f"Serialized user_phone: {data.get('user_phone')}")
    print(f"Serialized user_email: {data.get('user_email')}")
    print(f"Serialized payment_id: {data.get('payment_id')}")
    
    print("\nFull serialized data:")
    print(json.dumps(data, indent=2, default=str))
else:
    print("No bookings found")