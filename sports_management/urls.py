from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from rest_framework.permissions import AllowAny
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    return Response({
        'status': 'healthy',
        'version': '1.0.0',
    })


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/auth/', include('apps.users.urls')),
    path('api/v1/sports/', include('apps.sports.urls')),
    path('api/v1/venues/', include('apps.venues.urls')),
    path('api/v1/events/', include('apps.events.urls')),
    path('api/v1/teams/', include('apps.teams.urls')),
    path('api/v1/registrations/', include('apps.registrations.urls')),
    path('api/v1/matches/', include('apps.matches.urls')),
    path('api/v1/results/', include('apps.results.urls')),
    path('api/v1/notifications/', include('apps.notifications.urls')),
    path('api/v1/payments/', include('apps.payments.urls')),
    path('api/health/', health_check, name='health-check'),
    path('api/v1/', include('core.urls')),
]

if settings.DEBUG:
    urlpatterns += [path('__debug__/', include('debug_toolbar.urls'))]
