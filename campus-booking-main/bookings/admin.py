from django.contrib import admin

from .models import Room, Booking, BookingLog


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'room_type', 'capacity', 'location', 'is_active')
    list_filter = ('room_type', 'is_active')


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('room', 'date', 'start_time', 'end_time', 'requested_by', 'status')
    list_filter = ('status', 'room__room_type')


admin.site.register(BookingLog)