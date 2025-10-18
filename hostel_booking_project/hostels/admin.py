# hostels/admin.py

from django.contrib import admin
from .models import Hostel, Room, Bed, Review

@admin.register(Hostel)
class HostelAdmin(admin.ModelAdmin):
    # Include ID so it's visible in the list view
    list_display = ('id', 'name', 'address', 'warden')
    search_fields = ('name', 'address', 'warden__email')
    list_filter = ('warden',)

@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('hostel', 'room_type', 'capacity', 'price_per_night', 'monthly_rent')
    search_fields = ('hostel__name', 'room_type')
    list_filter = ('room_type',)

@admin.register(Bed)
class BedAdmin(admin.ModelAdmin):
    list_display = ('room', 'bed_number', 'is_available')
    search_fields = ('room__hostel__name', 'room__room_type', 'bed_number')
    list_filter = ('is_available',)
    list_editable = ('is_available',)

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    # Show hostel id as a separate column for quick reference and allow filtering by hostel
    list_display = ('id', 'hostel', 'user', 'rating', 'created_at')
    list_filter = ('rating', 'hostel')
    search_fields = ('hostel__name', 'user__email')