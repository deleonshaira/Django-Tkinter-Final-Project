from datetime import date, datetime, time, timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import services
from .forms import BookingForm, RegisterForm
from .models import Booking, Room


def role_required(check):
    """Login required + the given role check (else 403)."""
    def decorator(view):
        @login_required
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not check(request.user):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.save())
        return redirect('room_list')
    return render(request, 'registration/register.html', {'form': form})


@login_required
def room_list(request):
    return render(request, 'room_list.html', {'rooms': Room.objects.filter(is_active=True)})


@login_required
def room_calendar(request, room_id):
    room = get_object_or_404(Room, pk=room_id, is_active=True)
    try:
        anchor = date.fromisoformat(request.GET.get('week', ''))
    except ValueError:
        anchor = timezone.localdate()
    monday = anchor - timedelta(days=anchor.weekday())
    days = [monday + timedelta(days=i) for i in range(7)]
    live = list(Booking.objects.filter(
        room=room, date__range=(days[0], days[-1]),
        status__in=[Booking.PENDING, Booking.CLEARED, Booking.APPROVED]))

    rows = []
    for h in range(services.OPEN_HOUR, services.CLOSE_HOUR):
        cells = []
        for d in days:
            hit = next((b for b in live if b.date == d
                        and b.start_time < time(h + 1) and b.end_time > time(h)), None)
            cells.append({'date': d, 'booking': hit})
        rows.append({'label': f"{h:02d}:00", 'cells': cells})

    return render(request, 'calendar.html', {
        'room': room, 'days': days, 'rows': rows,
        'prev_week': monday - timedelta(days=7),
        'next_week': monday + timedelta(days=7),
    })


@login_required
def booking_create(request):
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            booking = services.submit_booking(form.save(commit=False), request.user)
            if booking.room.needs_higher_approval:
                messages.success(request, "Request sent. Social Hall bookings must be cleared "
                                          "by a higher-up before the admin can approve them.")
            else:
                messages.success(request, "Request sent. Waiting for admin approval.")
            return redirect('my_bookings')
    else:
        initial = {}
        if request.GET.get('room'):
            initial['room'] = request.GET['room']
        if request.GET.get('date'):
            initial['date'] = request.GET['date']
        if request.GET.get('start'):
            initial['start_time'] = request.GET['start']
            try:
                begin = datetime.strptime(request.GET['start'], '%H:%M')
                initial['end_time'] = (begin + timedelta(hours=1)).strftime('%H:%M')
            except ValueError:
                pass
        form = BookingForm(initial=initial)
    return render(request, 'booking_form.html', {'form': form})


@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(requested_by=request.user).select_related('room') \
        .order_by('-date', '-start_time')
    return render(request, 'my_bookings.html', {'bookings': bookings})


@login_required
@require_POST
def booking_cancel(request, pk):
    booking = get_object_or_404(Booking, pk=pk, requested_by=request.user)
    try:
        services.cancel_booking(booking, request.user)
        messages.success(request, "Booking cancelled.")
    except services.BookingError as e:
        messages.error(request, str(e))
    return redirect('my_bookings')


@role_required(services.is_higher_up)
def clearance_list(request):
    waiting = Booking.objects.filter(room__room_type=Room.SOCIAL_HALL,
                                     status=Booking.PENDING).select_related('room', 'requested_by')
    return render(request, 'clearance_list.html', {'bookings': waiting})


@role_required(services.is_higher_up)
@require_POST
def clearance_action(request, pk, action):
    booking = get_object_or_404(Booking, pk=pk)
    remarks = request.POST.get('remarks', '').strip()
    try:
        if action == 'clear':
            services.clear_booking(booking, request.user, remarks)
            messages.success(request, "Request cleared. The facility admin can now approve it.")
        elif action == 'reject':
            services.reject_booking(booking, request.user, remarks)
            messages.success(request, "Request rejected.")
    except services.BookingError as e:
        messages.error(request, str(e))
    return redirect('clearance_list')