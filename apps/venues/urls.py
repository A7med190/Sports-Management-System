from django.urls import path
from .views import (
    VenueListView, VenueCreateView, VenueDetailView, VenueUpdateView, VenueDeleteView,
    VenueImageUploadView, VenueImageDeleteView,
)

urlpatterns = [
    path('', VenueListView.as_view(), name='venue-list'),
    path('create/', VenueCreateView.as_view(), name='venue-create'),
    path('<int:venue_id>/', VenueDetailView.as_view(), name='venue-detail'),
    path('<int:venue_id>/update/', VenueUpdateView.as_view(), name='venue-update'),
    path('<int:venue_id>/delete/', VenueDeleteView.as_view(), name='venue-delete'),
    path('<int:venue_id>/images/upload/', VenueImageUploadView.as_view(), name='venue-image-upload'),
    path('images/<int:image_id>/delete/', VenueImageDeleteView.as_view(), name='venue-image-delete'),
]
