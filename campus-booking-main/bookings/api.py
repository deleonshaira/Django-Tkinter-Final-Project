import json
from functools import wraps

from django.contrib.auth import authenticate
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from . import services
from .models import ApiToken, Booking

# These views use a token in the "Authorization" header instead of cookies,
# so there is no ambient browser credential for CSRF to abuse -> csrf_exempt is safe here.


def _body(request):
    try:
        data = json.loads(request.body or b'{}')
        return data if isinstance(data, dict) else {}
    except ValueError:
        return {}


def token_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        header = request.headers.get('Authorization', '')
        if not header.startswith('Token '):
            return JsonResponse({'error': 'Authentication required.'}, status=401)
        try:
            token = ApiToken.objects.select_related('user').get(key=header[6:].strip())
        except ApiToken.DoesNotExist:
            return JsonResponse({'error': 'Invalid token.'}, status=401)
        if not services.is_admin(token.user):
            return JsonResponse({'error': 'Admin access only.'}, status=403)
        request.user = token.user
        return view(request, *args, **kwargs)
    return wrapper


def _serialize(b):
    return {
        'id': b.id,
        'room': b.room.name,
        'room_type': b.room.get_room_type_display(),
        'needs_higher_approval': b.room.needs_higher_approval,
        'requested_by': b.requested_by.username,
        'purpose': b.purpose,
        'date': b.date.isoformat(),
        'start': b.start_time.strftime('%H:%M'),
        'end': b.end_time.strftime('%H:%M'),
        'attendees': b.attendees,
        'status': b.status,
        'status_label': b.get_status_display(),
        'remarks': b.remarks,
        'conflicts': services.conflict_ids(b),
    }


@csrf_exempt
@require_http_methods(['POST'])
def api_login(request):
    data = _body(request)
    user = authenticate(request, username=data.get('username'), password=data.get('password'))
    if user is None:
        return JsonResponse({'error': 'Wrong username or password.'}, status=401)
    if not services.is_admin(user):
        return JsonResponse({'error': 'This dashboard is for facility admins only.'}, status=403)
    return JsonResponse({'token': ApiToken.for_user(user).key, 'username': user.username})


@csrf_exempt
@require_http_methods(['GET'])
@token_required
def api_bookings(request):
    qs = Booking.objects.select_related('room', 'requested_by')
    status = request.GET.get('status')
    if status:
        qs = qs.filter(status=status)
    return JsonResponse({'bookings': [_serialize(b) for b in qs]})


@csrf_exempt
@require_http_methods(['POST'])
@token_required
def api_booking_action(request, pk, action):
    booking = get_object_or_404(Booking, pk=pk)
    remarks = str(_body(request).get('remarks', '')).strip()
    try:
        if action == 'approve':
            services.approve_booking(booking, request.user, remarks)
        elif action == 'reject':
            services.reject_booking(booking, request.user, remarks)
        else:
            return JsonResponse({'error': 'Unknown action.'}, status=404)
    except services.BookingError as e:
        return JsonResponse({'error': str(e)}, status=400)
    return JsonResponse({'status': booking.status})


@csrf_exempt
@require_http_methods(['GET'])
@token_required
def api_heatmap(request):
    return JsonResponse(services.heatmap_data())


@csrf_exempt
@require_http_methods(['GET'])
@token_required
def api_utilization(request):
    return JsonResponse({'rooms': services.utilization_data()})