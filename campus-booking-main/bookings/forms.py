from datetime import time

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone

from . import services
from .models import Booking, Room


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['room', 'purpose', 'date', 'start_time', 'end_time', 'attendees']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
            'end_time': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['room'].queryset = Room.objects.filter(is_active=True)
        self.suggestions = None   # filled in when a conflict is found

    def clean(self):
        data = super().clean()
        room, day = data.get('room'), data.get('date')
        start, end = data.get('start_time'), data.get('end_time')
        attendees = data.get('attendees')
        if not (room and day and start and end):
            return data

        if end <= start:
            raise forms.ValidationError("End time must be later than start time.")
        if day < timezone.localdate():
            raise forms.ValidationError("You cannot book a date that has already passed.")
        if start < time(services.OPEN_HOUR) or end > time(services.CLOSE_HOUR):
            raise forms.ValidationError(
                f"Rooms are open {services.OPEN_HOUR}:00 to {services.CLOSE_HOUR}:00 only.")
        if attendees and attendees > room.capacity:
            raise forms.ValidationError(
                f"{room.name} holds {room.capacity} people; you entered {attendees}.")
        if services.approved_conflicts(room, day, start, end).exists():
            self.suggestions = services.suggest_alternatives(
                room, day, start, end, attendees or 1)
            raise forms.ValidationError(
                "That time is already taken by an approved booking. See the suggestions below.")
        return data


class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['username']