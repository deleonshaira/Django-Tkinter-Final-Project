from . import services


def roles(request):
    """Makes `perms_higher_up` available in every template (used by the navbar)."""
    return {'perms_higher_up': services.is_higher_up(request.user)}