from django.urls import path
from .views import (
    RegistrationListView, RegistrationCreateView, TeamRegistrationCreateView,
    RegistrationDetailView, RegistrationUpdateView,
    RegistrationApproveView, RegistrationRejectView, RegistrationCancelView,
    RegistrationBulkApproveView, RegistrationBulkRejectView, RegistrationExportView,
)

urlpatterns = [
    path('', RegistrationListView.as_view(), name='registration-list'),
    path('create/', RegistrationCreateView.as_view(), name='registration-create'),
    path('team/', TeamRegistrationCreateView.as_view(), name='team-registration-create'),
    path('<int:registration_id>/', RegistrationDetailView.as_view(), name='registration-detail'),
    path('<int:registration_id>/update/', RegistrationUpdateView.as_view(), name='registration-update'),
    path('<int:registration_id>/approve/', RegistrationApproveView.as_view(), name='registration-approve'),
    path('<int:registration_id>/reject/', RegistrationRejectView.as_view(), name='registration-reject'),
    path('<int:registration_id>/cancel/', RegistrationCancelView.as_view(), name='registration-cancel'),
    path('bulk-approve/', RegistrationBulkApproveView.as_view(), name='registration-bulk-approve'),
    path('bulk-reject/', RegistrationBulkRejectView.as_view(), name='registration-bulk-reject'),
    path('event/<int:event_id>/export/', RegistrationExportView.as_view(), name='registration-export'),
]
