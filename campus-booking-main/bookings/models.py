import secrets

from django.conf import settings
from django.db import models


class Room(models.Model):
    CLASSROOM = 'classroom'
    COMLAB = 'comlab'
    SOCIAL_HALL = 'social_hall'
    TYPE_CHOICES = [
        (CLASSROOM, 'Classroom'),
        (COMLAB, 'Computer Lab'),
        (SOCIAL_HALL, 'Social Hall'),
    ]

    name = models.CharField(max_length=60, unique=True)
    room_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=CLASSROOM)
    capacity = models.PositiveIntegerField(default=30)
    location = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['room_type', 'name']

    @property
    def needs_higher_approval(self):
        return self.room_type == self.SOCIAL_HALL

    def __str__(self):
        return f"{self.name} ({self.get_room_type_display()})"


class Booking(models.Model):
    PENDING = 'pending'      # waiting (for higher-up clearance if Social Hall, else for admin)
    CLEARED = 'cleared'      # Social Hall only: higher-up said yes, waiting for admin
    APPROVED = 'approved'
    REJECTED = 'rejected'
    CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (PENDING, 'Pending'),
        (CLEARED, 'Cleared by higher-up'),
        (APPROVED, 'Approved'),
        (REJECTED, 'Rejected'),
        (CANCELLED, 'Cancelled'),
    ]

    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name='bookings')
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                     related_name='bookings')
    purpose = models.CharField(max_length=150)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    attendees = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    remarks = models.TextField(blank=True)
    cleared_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name='+')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'start_time']

    def __str__(self):
        return f"{self.room.name} {self.date} {self.start_time:%H:%M}-{self.end_time:%H:%M}"


class BookingLog(models.Model):
    """Audit trail: who did what to which booking, and when."""
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='logs')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=30)
    remarks = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']


def _new_key():
    return secrets.token_hex(20)


class ApiToken(models.Model):
    """Login token used by the Tkinter dashboard."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    key = models.CharField(max_length=40, unique=True, default=_new_key)
    created = models.DateTimeField(auto_now_add=True)

    @classmethod
    def for_user(cls, user):
        token, _ = cls.objects.get_or_create(user=user)
        return token