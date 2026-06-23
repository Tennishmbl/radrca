from django.conf import settings

def session_timeout(request):
    return {
        'session_timeout': settings.SESSION_COOKIE_AGE,
        'session_timeout_warning': settings.SESSION_COOKIE_AGE - 1000,  # 1 minute before timeout
    }