from django.urls import path
from .views import (
    PaymentCreateView, PaymentStatusView, PaymentWebhookView,
    PaymentRefundView, PaymentHistoryView, EventRevenueView, InvoiceView,
)

urlpatterns = [
    path('create/', PaymentCreateView.as_view(), name='payment-create'),
    path('<int:payment_id>/', PaymentStatusView.as_view(), name='payment-status'),
    path('webhook/', PaymentWebhookView.as_view(), name='payment-webhook'),
    path('<int:payment_id>/refund/', PaymentRefundView.as_view(), name='payment-refund'),
    path('history/', PaymentHistoryView.as_view(), name='payment-history'),
    path('event/<int:event_id>/revenue/', EventRevenueView.as_view(), name='event-revenue'),
    path('<int:payment_id>/invoice/', InvoiceView.as_view(), name='invoice'),
]
