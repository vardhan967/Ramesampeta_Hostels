# hostels/serializers.py

from rest_framework import serializers
from typing import Optional
from .models import Hostel, Room, Bed, Booking, Review

class BedSerializer(serializers.ModelSerializer):
    """
    Serializer for the Bed model.
    """
    class Meta:
        model = Bed
        fields = '__all__'
    def validate_room(self, value):
        """Ensure the requesting user is the warden of the hostel that owns this room."""
        request = self.context.get('request')
        if request and request.user.is_authenticated and request.user.user_type == 'WARDEN':
            if value.hostel.warden != request.user:
                raise serializers.ValidationError('You are not the warden of the hostel for this room.')
        return value
        # room must be provided when creating a bed, but we validate
        # ownership in validate_room to ensure only wardens of the
        # parent hostel can add beds to that room.
        # (No read_only_fields here so create/update can set room)

class RoomSerializer(serializers.ModelSerializer):
    """
    Serializer for the Room model, with nested beds.
    """
    beds = BedSerializer(many=True, read_only=True)

    class Meta:
        model = Room
        fields = ['id', 'hostel', 'room_type', 'capacity', 'price_per_night', 'monthly_rent', 'room_number', 'manually_entered', 'beds']
    def validate_hostel(self, value):
        """Ensure only the hostel's warden can create/update rooms for it."""
        request = self.context.get('request')
        if request and request.user.is_authenticated and request.user.user_type == 'WARDEN':
            if value.warden != request.user:
                raise serializers.ValidationError('You are not the warden of the specified hostel.')
        return value
        # Allow the hostel to be supplied when creating/updating a room,
        # but validate ownership in validate_hostel so a warden can only
        # create rooms for hostels they manage.
        # (hostel remains writable here)

class ReviewSerializer(serializers.ModelSerializer):
    """
    Serializer for the Review model.
    """
    user_email = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ['id', 'user', 'hostel', 'user_email', 'rating', 'review_text', 'created_at']
        # --- CRITICAL FIX ---
        read_only_fields = ('user', 'user_email',) # Removed 'hostel' from read_only_fields
        # --- END CRITICAL FIX ---
        
    def get_user_email(self, obj):
        return obj.user.email  # type: ignore

class BookingSerializer(serializers.ModelSerializer):
    """
    Serializer for the Booking model.
    """
    user_email = serializers.SerializerMethodField()
    user_phone = serializers.SerializerMethodField()
    # Hide payment details in discovery mode

    class Meta:
        model = Booking
        fields = ['id', 'user', 'user_email', 'user_phone', 'bed', 'check_in_date', 'check_out_date', 'status', 'total_price', 'created_at']
        read_only_fields = ('user', 'status')

    def get_user_email(self, obj):
        return obj.user.email  # type: ignore

    def get_user_phone(self, obj):
        return getattr(obj.user, 'phone_number', None)

    # Payment ID intentionally omitted from serializer output

class HostelSerializer(serializers.ModelSerializer):
    """
    Serializer for the Hostel model, with nested rooms and reviews.
    """
    rooms = RoomSerializer(many=True, read_only=True)
    reviews = ReviewSerializer(many=True, read_only=True)
    
    warden_name = serializers.CharField(source='warden.name', read_only=True)
    # Computed helper fields: minimum daily/monthly prices per room type
    private_price_per_day = serializers.SerializerMethodField()
    private_monthly_rent_min = serializers.SerializerMethodField()
    dorm_price_per_day = serializers.SerializerMethodField()
    dorm_monthly_rent_min = serializers.SerializerMethodField()
    # Hostel-level defaults (writable so wardens/admin can update via API or admin)
    default_price_per_day = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True)
    default_monthly_rent = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True)
    images = serializers.ListField(child=serializers.CharField(), required=False, allow_null=True)
    amenities = serializers.ListField(child=serializers.CharField(), required=False, allow_null=True)
    features = serializers.ListField(child=serializers.CharField(), required=False, allow_null=True)

    class Meta:
        model = Hostel
        fields = [
            'id', 'name', 'address', 'description', 'contact_email', 'contact_phone',
            'images', 'amenities', 'features', 'warden', 'warden_name', 'rooms', 'reviews',
            'private_price_per_day', 'private_monthly_rent_min', 'dorm_price_per_day', 'dorm_monthly_rent_min',
            'default_price_per_day', 'default_monthly_rent'
        ]
        read_only_fields = ('warden', 'warden_name',)

    def validate(self, attrs):
        # Ensure nested validations don't accidentally rely on missing context
        return super().validate(attrs)

    def _min_room_field(self, obj, room_type, field_name):
        """Return the minimum non-null value for `field_name` among rooms of `room_type`.

        Uses the related queryset (obj.rooms) properly and does minimal DB work.
        """
        try:
            qs = obj.rooms.filter(room_type=room_type)
        except Exception:
            # If rooms relation isn't available, return None
            return None

        # Pull values directly from the DB and exclude nulls
        values = list(qs.values_list(field_name, flat=True))
        # Filter out None
        values = [v for v in values if v is not None]
        if not values:
            return None
        # Return stringified minimum (keeps JSON simple and avoids Decimal serialization issues)
        return str(min(values))

    def get_private_price_per_day(self, obj):
        # Prefer hostel-level default if set
        if getattr(obj, 'default_price_per_day', None) is not None:
            return str(obj.default_price_per_day)
        annotated = getattr(obj, 'private_price_per_day', None)
        if annotated is not None:
            return str(annotated)
        return self._min_room_field(obj, 'PRIVATE', 'price_per_night')

    def get_private_monthly_rent_min(self, obj):
        if getattr(obj, 'default_monthly_rent', None) is not None:
            return str(obj.default_monthly_rent)
        annotated = getattr(obj, 'private_monthly_rent_min', None)
        if annotated is not None:
            return str(annotated)
        return self._min_room_field(obj, 'PRIVATE', 'monthly_rent')

    def get_dorm_price_per_day(self, obj):
        if getattr(obj, 'default_price_per_day', None) is not None:
            return str(obj.default_price_per_day)
        annotated = getattr(obj, 'dorm_price_per_day', None)
        if annotated is not None:
            return str(annotated)
        return self._min_room_field(obj, 'DORM', 'price_per_night')

    def get_dorm_monthly_rent_min(self, obj):
        if getattr(obj, 'default_monthly_rent', None) is not None:
            return str(obj.default_monthly_rent)
        annotated = getattr(obj, 'dorm_monthly_rent_min', None)
        if annotated is not None:
            return str(annotated)
        return self._min_room_field(obj, 'DORM', 'monthly_rent')


    # NOTE: keep RoomSerializer validations side-by-side with BedSerializer
