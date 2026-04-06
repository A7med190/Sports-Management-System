from django.urls import path
from .views import (
    EventListView, EventCreateView, EventDetailView, EventUpdateView, EventDeleteView,
    EventPublishView, EventOpenRegistrationView, EventCloseRegistrationView,
    EventStartView, EventCompleteView, EventCancelView,
    EventGalleryUploadView, EventStatisticsView, EventRegistrantsView,
    CategoryListView, CategoryCreateView, CategoryDetailView, CategoryUpdateView,
)

urlpatterns = [
    path('', EventListView.as_view(), name='event-list'),
    path('create/', EventCreateView.as_view(), name='event-create'),
    path('<int:event_id>/', EventDetailView.as_view(), name='event-detail'),
    path('<int:event_id>/update/', EventUpdateView.as_view(), name='event-update'),
    path('<int:event_id>/delete/', EventDeleteView.as_view(), name='event-delete'),
    path('<int:event_id>/publish/', EventPublishView.as_view(), name='event-publish'),
    path('<int:event_id>/open-registration/', EventOpenRegistrationView.as_view(), name='event-open-registration'),
    path('<int:event_id>/close-registration/', EventCloseRegistrationView.as_view(), name='event-close-registration'),
    path('<int:event_id>/start/', EventStartView.as_view(), name='event-start'),
    path('<int:event_id>/complete/', EventCompleteView.as_view(), name='event-complete'),
    path('<int:event_id>/cancel/', EventCancelView.as_view(), name='event-cancel'),
    path('<int:event_id>/gallery/', EventGalleryUploadView.as_view(), name='event-gallery'),
    path('<int:event_id>/statistics/', EventStatisticsView.as_view(), name='event-statistics'),
    path('<int:event_id>/registrants/', EventRegistrantsView.as_view(), name='event-registrants'),
    path('categories/', CategoryListView.as_view(), name='category-list'),
    path('categories/create/', CategoryCreateView.as_view(), name='category-create'),
    path('categories/<int:category_id>/', CategoryDetailView.as_view(), name='category-detail'),
    path('categories/<int:category_id>/update/', CategoryUpdateView.as_view(), name='category-update'),
]
