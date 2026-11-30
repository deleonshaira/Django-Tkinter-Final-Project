import random
from datetime import time, timedelta

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.utils import timezone

from bookings import services
from bookings.models import Booking, Room


class Command(BaseCommand):
    help = "Create demo roles, users, rooms and sample bookings."

    def handle(self, *args, **options):
        random.seed(7)
        admin_g, _ = Group.objects.get_or_create(name='Facility Admin')
        higher_g, _ = Group.objects.get_or_create(name='Higher-Up')

        def make_user(username, group=None):
            user, created = User.objects.get_or_create(username=username)
            if created:
                user.set_password('Pass1234!')   # demo password only
                user.save()
            if group:
                user.groups.add(group)
            return user

        make_user('admin1', admin_g)
        make_user('dean', higher_g)
        students = [make_user('student1'), make_user('student2'), make_user('teacher1')]

        rooms = []
        for name, kind, cap, loc in [
            ('Room 101', Room.CLASSROOM, 40, 'Main Building, 1F'),
            ('Room 102', Room.CLASSROOM, 40, 'Main Building, 1F'),
            ('Room 201', Room.CLASSROOM, 35, 'Main Building, 2F'),
            ('ComLab 1', Room.COMLAB, 30, 'IT Building'),
            ('ComLab 2', Room.COMLAB, 30, 'IT Building'),
            ('Social Hall', Room.SOCIAL_HALL, 200, 'Ground Floor'),
        ]:
            room, _ = Room.objects.get_or_create(
                name=name, defaults={'room_type': kind, 'capacity': cap, 'location': loc})
            rooms.append(room)

        if Booking.objects.exists():
            self.stdout.write("Bookings already exist - skipping sample bookings.")
            return

        today = timezone.localdate()
        purposes = ['Lecture', 'Python Lab', 'Org Meeting', 'Review Session', 'Workshop', 'Defense Rehearsal']
        made = 0
        for offset in range(-30, 8):
            day = today + timedelta(days=offset)
            if day.weekday() == 6:
                continue
            for _ in range(random.randint(3, 7)):
                room = random.choice(rooms)
                start_h = random.choice([8, 8, 9, 10, 10, 13, 13, 14, 15])   # weights make 10:00 & 13:00 "busy"
                start, end = time(start_h), time(start_h + random.choice([1, 2]))
                if services.approved_conflicts(room, day, start, end).exists():
                    continue
                Booking.objects.create(
                    room=room, requested_by=random.choice(students), purpose=random.choice(purposes),
                    date=day, start_time=start, end_time=end, attendees=random.randint(5, room.capacity),
                    status=Booking.APPROVED if offset < 5 else Booking.PENDING)
                made += 1
        self.stdout.write(self.style.SUCCESS(f"Seeded {made} bookings."))
        self.stdout.write("Demo logins (password Pass1234!): admin1, dean, student1, student2, teacher1")