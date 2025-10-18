# hostels/views.py

from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError 
from django.shortcuts import get_object_or_404
from django.db.models import Q 
from rest_framework.decorators import action
from django.db.models import F
from datetime import timedelta

from .models import Hostel, Room, Bed, Booking, Review
from .serializers import HostelSerializer, RoomSerializer, BedSerializer, BookingSerializer, ReviewSerializer
from django.db.models import Min, Case, When, DecimalField, Value


class IsWardenOrReadOnly(permissions.BasePermission):
    """
    Custom permission to allow only Wardens to edit.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        # Note: assumes request.user is the custom User model instance
        return request.user and request.user.is_authenticated and request.user.user_type == 'WARDEN'

class IsAuthenticatedOrReadOnly(permissions.BasePermission):
    """
    Custom permission to allow any user to read, but only authenticated users to create/edit.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_authenticated

class HostelViewSet(viewsets.ModelViewSet):
    queryset = Hostel.objects.all()
    serializer_class = HostelSerializer
    permission_classes = [IsWardenOrReadOnly]

    def get_queryset(self):
        queryset = super().get_queryset()
        warden_id = self.request.query_params.get('warden')
        if warden_id:
            queryset = queryset.filter(warden__id=warden_id)
        # Annotate minimum daily and monthly prices per room type to avoid N+1 in serializer
        queryset = queryset.annotate(
            private_price_per_day=Min(Case(When(rooms__room_type='PRIVATE', then='rooms__price_per_night'), default=Value(None), output_field=DecimalField())),
            private_monthly_rent_min=Min(Case(When(rooms__room_type='PRIVATE', then='rooms__monthly_rent'), default=Value(None), output_field=DecimalField())),
            dorm_price_per_day=Min(Case(When(rooms__room_type='DORM', then='rooms__price_per_night'), default=Value(None), output_field=DecimalField())),
            dorm_monthly_rent_min=Min(Case(When(rooms__room_type='DORM', then='rooms__monthly_rent'), default=Value(None), output_field=DecimalField())),
        )
        return queryset

    def perform_create(self, serializer):
        serializer.save(warden=self.request.user)

class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.all()
    serializer_class = RoomSerializer
    permission_classes = [IsWardenOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated and user.user_type == 'WARDEN':
            # Wardens only see rooms for hostels they manage
            return Room.objects.filter(hostel__warden=user)
        # Non-wardens only get read-only access (permission class already enforces)
        return Room.objects.all()

    def perform_create(self, serializer):
        hostel = serializer.validated_data.get('hostel')
        user = self.request.user
        # Ensure only the hostel's warden can create rooms for it
        if hostel and hostel.warden != user:
            raise ValidationError('You are not the warden of the specified hostel.')
        serializer.save()

    def perform_update(self, serializer):
        # Ensure warden owns the hostel related to this room
        hostel = serializer.validated_data.get('hostel') or serializer.instance.hostel
        user = self.request.user
        if hostel and hostel.warden != user:
            raise ValidationError('You are not allowed to modify this room.')
        serializer.save()

    def perform_destroy(self, instance):
        user = self.request.user
        if instance.hostel.warden != user:
            raise ValidationError('You are not allowed to delete this room.')
        instance.delete()

class BedViewSet(viewsets.ModelViewSet):
    queryset = Bed.objects.all()
    serializer_class = BedSerializer
    permission_classes = [IsWardenOrReadOnly]

    @action(detail=True, methods=['get'], permission_classes=[permissions.AllowAny])
    def booked_dates(self, request, pk=None):
        """
        Returns a list of date ranges that are already booked for a specific bed.
        """
        bed = get_object_or_404(Bed, pk=pk)
        
        booked_ranges = Booking.objects.filter(
            bed=bed,
            status__in=['PENDING', 'CONFIRMED']
        ).values('check_in_date', 'check_out_date')
        
        # Format the output for the frontend
        data = []
        for booking in booked_ranges:
            data.append({
                'start': booking['check_in_date'],
                'end': booking['check_out_date']
            })
            
        return Response(data)

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated and user.user_type == 'WARDEN':
            # Wardens only see beds for rooms in hostels they manage
            return Bed.objects.filter(room__hostel__warden=user)
        return Bed.objects.all()

    def perform_create(self, serializer):
        room = serializer.validated_data.get('room')
        user = self.request.user
        if room and room.hostel.warden != user:
            raise ValidationError('You are not the warden of the hostel for this room.')
        serializer.save()

    def perform_update(self, serializer):
        room = serializer.validated_data.get('room') or serializer.instance.room
        user = self.request.user
        if room and room.hostel.warden != user:
            raise ValidationError('You are not allowed to modify this bed.')
        serializer.save()

    def perform_destroy(self, instance):
        user = self.request.user
        if instance.room.hostel.warden != user:
            raise ValidationError('You are not allowed to delete this bed.')
        instance.delete()


class BookingViewSet(viewsets.ModelViewSet):
    """
    API endpoint for Bookings. Implements critical availability check and price calculation.
    """
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated:
            if user.user_type == 'WARDEN':
                # Wardens see bookings for their managed hostels
                return Booking.objects.filter(bed__room__hostel__warden=user).order_by('-created_at')
            # Regular users see only their own bookings
            return Booking.objects.filter(user=user).order_by('-created_at')
        return Booking.objects.none()

    def perform_create(self, serializer):
        from django.db import transaction

        bed = serializer.validated_data['bed']
        check_in = serializer.validated_data['check_in_date']
        check_out = serializer.validated_data['check_out_date']

        # Use a transaction and lock the bed row to prevent concurrent bookings
        # from creating overlapping reservations in a race condition. This keeps
        # the availability check and booking creation atomic.
        with transaction.atomic():
            # Lock the bed row (and by extension its room/hostel via FK) for update
            bed = Bed.objects.select_for_update().get(pk=bed.pk)

            # --- CRITICAL AVAILABILITY CHECK ---

            # 1. Ensure Check-in is strictly before Check-out
            if check_in >= check_out:
                raise ValidationError("Check-out date must be after check-in date.")

            # Check for overlapping bookings on this specific bed
            # Overlap = (New start < Existing end) AND (Existing start < New end)
            overlap_exists = Booking.objects.filter(
                bed=bed,
                status__in=['PENDING', 'CONFIRMED']
            ).filter(
                Q(check_in_date__lt=check_out) & Q(check_out_date__gt=check_in)
            ).exists()

            if overlap_exists:
                # Raise a DRF ValidationError, which returns a 400 Bad Request
                raise ValidationError("This bed is already booked for the selected dates.")

            # --- END AVAILABILITY CHECK ---

            # Calculate the number of nights
            num_nights = (check_out - check_in).days

            # Calculate the total price based on the room pricing
            total_price = num_nights * bed.room.price_per_night

            # Save the booking with the authenticated user and calculated price
            serializer.save(user=self.request.user, total_price=total_price)


class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def perform_create(self, serializer):
        # Defensive check: ensure the user hasn't already reviewed this hostel
        hostel = serializer.validated_data.get('hostel')
        user = self.request.user
        if Review.objects.filter(hostel=hostel, user=user).exists():
            raise ValidationError('You have already submitted a review for this hostel.')
        serializer.save(user=user)