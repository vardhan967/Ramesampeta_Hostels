# hostels/models.py

from django.db import models
from django.conf import settings

class Hostel(models.Model):
    """
    A model to represent a hostel with detailed information.
    """
    name = models.CharField(max_length=255)
    address = models.CharField(max_length=255)
    description = models.TextField()
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=20)
    images = models.JSONField(default=list, blank=True, null=True)  # Stores image URLs
    amenities = models.JSONField(default=list, blank=True, null=True) # e.g., ["Wi-Fi", "Laundry", "Gym"]
    features = models.JSONField(default=list, blank=True, null=True)  # e.g., ["Pet-friendly", "24/7 Front Desk"]
    
    warden = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='managed_hostels'
    )

    # Default pricing for display/policy purposes at the hostel level
    # These are used as representative prices when rooms don't define per-room pricing
    default_price_per_day = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, help_text="Representative daily price for the hostel")
    default_monthly_rent = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, help_text="Representative monthly rent for the hostel")
    
    def __str__(self):
        return self.name

class Room(models.Model):
    """
    A model to represent a room within a hostel.
    """
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name='rooms')
    
    ROOM_TYPES = (
        ('PRIVATE', 'Private'),
        ('DORM', 'Dormitory'),
    )
    room_type = models.CharField(max_length=10, choices=ROOM_TYPES)
    
    capacity = models.PositiveIntegerField(help_text="Max number of people for this room")
    price_per_night = models.DecimalField(max_digits=10, decimal_places=2, help_text="Price for a one-day stay")
    monthly_rent = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, help_text="Price for a one-month stay")
    room_number = models.CharField(max_length=50, blank=True, null=True, help_text="Optional room identifier, e.g., 'A-101'")
    manually_entered = models.BooleanField(default=True, help_text="True when room was added manually; False when bulk/generated")
    
    def __str__(self):
        label = f"{self.hostel.name} - {self.room_type} Room"
        if self.room_number:
            label = f"{label} ({self.room_number})"
        return label

class Bed(models.Model):
    """
    A model to represent an individual bed within a room.
    """
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='beds')
    bed_number = models.PositiveIntegerField()
    is_available = models.BooleanField(default=True)

    class Meta:
        # A room can't have two beds with the same bed number
        unique_together = ('room', 'bed_number')

    def __str__(self):
        return f"{self.room} - Bed #{self.bed_number}"

class Booking(models.Model):
    """
    A model to record a booking made by a user for a specific bed.
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookings')
    bed = models.ForeignKey(Bed, on_delete=models.CASCADE, related_name='bookings')
    check_in_date = models.DateField()
    check_out_date = models.DateField()
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('CONFIRMED', 'Confirmed'),
        ('CANCELED', 'Canceled'),
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    payment_id = models.CharField(max_length=100, blank=True, null=True, help_text="Razorpay or payment transaction ID")

    def __str__(self):
        return f"Booking for {self.user.email} at {self.bed.room.hostel.name}"

class Review(models.Model):
    """
    A model for user reviews and ratings of a hostel.
    """
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews')
    
    rating = models.PositiveIntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    review_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Review for {self.hostel.name} by {self.user.email}"
    
    class Meta:
        # Ensure a user can only leave one review per hostel
        constraints = [
            models.UniqueConstraint(fields=['hostel', 'user'], name='unique_review_per_user')
        ]