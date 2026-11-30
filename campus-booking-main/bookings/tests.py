from datetime import time, timedelta

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from . import services
from .forms import BookingForm
from .models import Booking, Room


class BookingRulesTests(TestCase):
    def setUp(self):
        self.tomorrow = timezone.localdate() + timedelta(days=1)
        self.admin = User.objects.create_user('admin1', password='pw')
        self.admin.groups.add(Group.objects.create(name='Facility Admin'))
        self.dean = User.objects.create_user('dean', password='pw')
        self.dean.groups.add(Group.objects.create(name='Higher-Up'))
        self.student = User.objects.create_user('stu', password='pw')
        self.room = Room.objects.create(name='R1', room_type=Room.CLASSROOM, capacity=30)
        self.room2 = Room.objects.create(name='R2', room_type=Room.CLASSROOM, capacity=30)
        self.hall = Room.objects.create(name='Hall', room_type=Room.SOCIAL_HALL, capacity=200)

    def make(self, room, start=9, end=11, status=Booking.PENDING):
        return Booking.objects.create(room=room, requested_by=self.student, purpose='x',
                                      date=self.tomorrow, start_time=time(start),
                                      end_time=time(end), attendees=5, status=status)

    def form(self, room, start='10:00', end='12:00', attendees=5):
        return BookingForm({'room': room.id, 'purpose': 'Test', 'date': self.tomorrow,
                            'start_time': start, 'end_time': end, 'attendees': attendees})

    def test_overlap_with_approved_is_rejected_with_suggestions(self):
        self.make(self.room, 9, 11, Booking.APPROVED)
        form = self.form(self.room, '10:00', '12:00')
        self.assertFalse(form.is_valid())
        self.assertTrue(form.suggestions['times'])
        self.assertIn(self.room2, form.suggestions['rooms'])

    def test_back_to_back_is_not_a_conflict(self):
        self.make(self.room, 9, 11, Booking.APPROVED)
        self.assertTrue(self.form(self.room, '11:00', '12:00').is_valid())

    def test_pending_does_not_block_but_is_flagged(self):
        other = self.make(self.room, 9, 11)
        mine = self.make(self.room, 10, 12)
        self.assertTrue(self.form(self.room, '10:00', '11:00').is_valid())
        self.assertIn(other.id, services.conflict_ids(mine))

    def test_social_hall_needs_higher_up_before_admin(self):
        b = self.make(self.hall)
        with self.assertRaises(services.BookingError):
            services.approve_booking(b, self.admin)
        services.clear_booking(b, self.dean)
        services.approve_booking(b, self.admin)
        b.refresh_from_db()
        self.assertEqual(b.status, Booking.APPROVED)
        self.assertEqual(b.logs.count(), 2)

    def test_classroom_does_not_need_clearance(self):
        b = self.make(self.room)
        services.approve_booking(b, self.admin)
        self.assertEqual(b.status, Booking.APPROVED)

    def test_reject_requires_reason(self):
        with self.assertRaises(services.BookingError):
            services.reject_booking(self.make(self.room), self.admin, '  ')

    def test_cannot_approve_into_taken_slot(self):
        self.make(self.room, 9, 11, Booking.APPROVED)
        with self.assertRaises(services.BookingError):
            services.approve_booking(self.make(self.room, 10, 12), self.admin)


class ApiSecurityTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user('admin1', password='pw')
        self.admin.groups.add(Group.objects.create(name='Facility Admin'))
        User.objects.create_user('stu', password='pw')

    def test_api_requires_token(self):
        self.assertEqual(self.client.get(reverse('api_bookings')).status_code, 401)

    def test_student_cannot_log_in_to_dashboard(self):
        r = self.client.post(reverse('api_login'), {'username': 'stu', 'password': 'pw'},
                             content_type='application/json')
        self.assertEqual(r.status_code, 403)

    def test_admin_login_gives_working_token(self):
        r = self.client.post(reverse('api_login'), {'username': 'admin1', 'password': 'pw'},
                             content_type='application/json')
        self.assertEqual(r.status_code, 200)
        token = r.json()['token']
        r2 = self.client.get(reverse('api_bookings'), headers={'Authorization': f'Token {token}'})
        self.assertEqual(r2.status_code, 200)