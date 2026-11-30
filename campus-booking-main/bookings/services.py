"""All business rules live here so the website AND the API behave identically."""
from datetime import datetime, time, timedelta

from django.db import transaction

from .models import Booking, BookingLog, Room

OPEN_HOUR = 7      # rooms open 7:00
CLOSE_HOUR = 21    # and close 21:00
STEP_MINUTES = 30  # granularity for suggested times
DAY_NAMES = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']


class BookingError(Exception):
    """A rule was broken (shown to the user as a message)."""


# ---------- roles ----------
def is_admin(user):
    return user.is_authenticated and (
        user.is_superuser or user.groups.filter(name='Facility Admin').exists())


def is_higher_up(user):
    return user.is_authenticated and user.groups.filter(name='Higher-Up').exists()


# ---------- conflict detection ----------
def _overlapping(room, day, start, end, statuses, exclude_id=None):
    qs = Booking.objects.filter(room=room, date=day, status__in=statuses,
                                start_time__lt=end, end_time__gt=start)
    if exclude_id:
        qs = qs.exclude(pk=exclude_id)
    return qs


def approved_conflicts(room, day, start, end, exclude_id=None):
    """HARD conflict: the slot is already taken by an approved booking."""
    return _overlapping(room, day, start, end, [Booking.APPROVED], exclude_id)


def competing_requests(room, day, start, end, exclude_id=None):
    """SOFT conflict: other requests still waiting for the same slot."""
    return _overlapping(room, day, start, end,
                        [Booking.PENDING, Booking.CLEARED], exclude_id)


def conflict_ids(booking):
    """IDs of other live bookings overlapping this one (used by the admin dashboard)."""
    qs = _overlapping(booking.room, booking.date, booking.start_time, booking.end_time,
                      [Booking.PENDING, Booking.CLEARED, Booking.APPROVED], booking.pk)
    return list(qs.values_list('id', flat=True))


# ---------- suggested alternatives ----------
def _minutes(day, start, end):
    return int((datetime.combine(day, end) - datetime.combine(day, start)).total_seconds() // 60)


def free_slots(room, day, duration_minutes):
    """Every start time (30-min steps) where a booking of this length fits."""
    taken = list(Booking.objects.filter(room=room, date=day, status=Booking.APPROVED))
    slots = []
    cursor = datetime.combine(day, time(OPEN_HOUR))
    closing = datetime.combine(day, time(CLOSE_HOUR))
    length = timedelta(minutes=duration_minutes)
    while cursor + length <= closing:
        s, e = cursor.time(), (cursor + length).time()
        if not any(b.start_time < e and b.end_time > s for b in taken):
            slots.append((s, e))
        cursor += timedelta(minutes=STEP_MINUTES)
    return slots


def suggest_alternatives(room, day, start, end, attendees=1, limit=3):
    """Nearest free times in the same room + other free rooms of the same type."""
    wanted = datetime.combine(day, start)
    slots = free_slots(room, day, _minutes(day, start, end))
    slots.sort(key=lambda se: abs((datetime.combine(day, se[0]) - wanted).total_seconds()))
    times = sorted(slots[:limit])
    rooms = [r for r in Room.objects.filter(room_type=room.room_type, is_active=True,
                                            capacity__gte=attendees).exclude(pk=room.pk)
             if not approved_conflicts(r, day, start, end).exists()]
    return {'times': times, 'rooms': rooms[:limit]}


# ---------- workflow ----------
def _log(booking, actor, action, remarks=''):
    BookingLog.objects.create(booking=booking, actor=actor, action=action, remarks=remarks)


def submit_booking(booking, actor):
    booking.requested_by = actor
    booking.status = Booking.PENDING
    booking.save()
    _log(booking, actor, 'submitted')
    return booking


@transaction.atomic
def clear_booking(booking, actor, remarks=''):
    """Higher-up says yes to a Social Hall request."""
    if not booking.room.needs_higher_approval:
        raise BookingError("Only Social Hall requests need higher-up clearance.")
    if booking.status != Booking.PENDING:
        raise BookingError("Only pending requests can be cleared.")
    booking.status = Booking.CLEARED
    booking.cleared_by = actor
    booking.remarks = remarks
    booking.save()
    _log(booking, actor, 'cleared by higher-up', remarks)


@transaction.atomic
def approve_booking(booking, actor, remarks=''):
    """Final approval by the facility admin."""
    needed = Booking.CLEARED if booking.room.needs_higher_approval else Booking.PENDING
    if booking.status != needed:
        if booking.room.needs_higher_approval:
            raise BookingError("Social Hall bookings need higher-up clearance before final approval.")
        raise BookingError("Only pending requests can be approved.")
    if approved_conflicts(booking.room, booking.date, booking.start_time,
                          booking.end_time, booking.pk).exists():
        raise BookingError("This slot now conflicts with an already approved booking. "
                           "Reject this request or ask the requester to pick another time.")
    booking.status = Booking.APPROVED
    booking.reviewed_by = actor
    booking.remarks = remarks
    booking.save()
    _log(booking, actor, 'approved', remarks)


@transaction.atomic
def reject_booking(booking, actor, remarks):
    if not remarks.strip():
        raise BookingError("Please give a reason when rejecting a request.")
    if booking.status not in (Booking.PENDING, Booking.CLEARED):
        raise BookingError("Only pending or cleared requests can be rejected.")
    booking.status = Booking.REJECTED
    booking.reviewed_by = actor
    booking.remarks = remarks
    booking.save()
    _log(booking, actor, 'rejected', remarks)


@transaction.atomic
def cancel_booking(booking, actor):
    if booking.status not in (Booking.PENDING, Booking.CLEARED, Booking.APPROVED):
        raise BookingError("This booking can no longer be cancelled.")
    booking.status = Booking.CANCELLED
    booking.save()
    _log(booking, actor, 'cancelled')


# ---------- analytics ----------
def heatmap_data():
    """Approved bookings per weekday x hour -> matrix[7][hours]."""
    hours = list(range(OPEN_HOUR, CLOSE_HOUR))
    matrix = [[0] * len(hours) for _ in DAY_NAMES]
    for b in Booking.objects.filter(status=Booking.APPROVED):
        for i, h in enumerate(hours):
            if b.start_time < time(h + 1) and b.end_time > time(h):
                matrix[b.date.weekday()][i] += 1
    return {'days': DAY_NAMES, 'hours': hours, 'matrix': matrix}


def utilization_data(days=30):
    """Booked hours per room over the last `days` days vs. available hours."""
    from django.utils import timezone
    today = timezone.localdate()
    since = today - timedelta(days=days - 1)
    available = days * (CLOSE_HOUR - OPEN_HOUR)
    result = []
    for room in Room.objects.filter(is_active=True):
        bookings = Booking.objects.filter(room=room, status=Booking.APPROVED,
                                          date__range=(since, today))
        minutes = sum(_minutes(b.date, b.start_time, b.end_time) for b in bookings)
        hours = round(minutes / 60, 1)
        result.append({'room': room.name, 'type': room.get_room_type_display(),
                       'bookings': bookings.count(), 'hours': hours,
                       'percent': round(hours / available * 100, 1)})
    return result   