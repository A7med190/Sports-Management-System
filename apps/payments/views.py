import stripe
from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.conf import settings
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser

from .models import Payment
from .serializers import PaymentSerializer, PaymentCreateSerializer
from core.responses import success_response, error_response
from core.permissions import IsOrganizer, IsAdmin

stripe.api_key = settings.STRIPE_SECRET_KEY


class PaymentCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        from apps.registrations.models import Registration
        try:
            registration = Registration.objects.get(
                id=serializer.validated_data['registration_id'],
            )
        except Registration.DoesNotExist:
            return error_response(message='Registration not found.', status_code=status.HTTP_404_NOT_FOUND)

        if registration.user != request.user and registration.event.organizer != request.user and request.user.role != 'ADMIN':
            return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)

        if Payment.objects.filter(registration=registration).exists():
            return error_response(message='Payment already exists for this registration.')

        if serializer.validated_data['method'] == 'STRIPE':
            try:
                intent = stripe.PaymentIntent.create(
                    amount=int(Decimal(serializer.validated_data['amount']) * 100),
                    currency=serializer.validated_data['currency'].lower(),
                    metadata={'registration_id': registration.id, 'user_id': request.user.id},
                )
                payment = Payment.objects.create(
                    registration=registration,
                    amount=serializer.validated_data['amount'],
                    currency=serializer.validated_data['currency'],
                    method='STRIPE',
                    transaction_id=intent.id,
                    status='PENDING',
                    metadata={'client_secret': intent.client_secret},
                )
                return success_response(
                    data={
                        'payment_id': payment.id,
                        'client_secret': intent.client_secret,
                        'amount': str(payment.amount),
                    },
                    message='Payment intent created.',
                    status_code=status.HTTP_201_CREATED,
                )
            except stripe.error.StripeError as e:
                return error_response(message=str(e))

        payment = Payment.objects.create(
            registration=registration,
            amount=serializer.validated_data['amount'],
            currency=serializer.validated_data['currency'],
            method=serializer.validated_data['method'],
            status='PENDING',
        )
        return success_response(data=PaymentSerializer(payment).data, message='Payment created.', status_code=status.HTTP_201_CREATED)


class PaymentStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, payment_id):
        try:
            payment = Payment.objects.select_related('registration').get(id=payment_id)
            if payment.registration.user != request.user and request.user.role != 'ADMIN':
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            return success_response(data=PaymentSerializer(payment).data)
        except Payment.DoesNotExist:
            return error_response(message='Payment not found.', status_code=status.HTTP_404_NOT_FOUND)


class PaymentWebhookView(APIView):
    permission_classes = []
    authentication_classes = []

    def post(self, request):
        payload = request.body
        sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')

        try:
            event = stripe.Webhook.construct_event(payload, sig_header, settings.STRIPE_WEBHOOK_SECRET)
        except ValueError:
            return error_response(message='Invalid payload.', status_code=status.HTTP_400_BAD_REQUEST)
        except stripe.error.SignatureVerificationError:
            return error_response(message='Invalid signature.', status_code=status.HTTP_400_BAD_REQUEST)

        if event.type == 'payment_intent.succeeded':
            intent = event.data.object
            try:
                payment = Payment.objects.get(transaction_id=intent.id)
                payment.status = 'COMPLETED'
                payment.paid_at = timezone.now()
                payment.metadata = {**payment.metadata, 'stripe_event_id': event.id}
                payment.save(update_fields=['status', 'paid_at', 'metadata'])
                payment.registration.payment_status = 'PAID'
                payment.registration.save(update_fields=['payment_status'])

                from apps.notifications.views import NotificationService
                if payment.registration.user:
                    NotificationService.create(
                        user=payment.registration.user,
                        notification_type='PAYMENT_RECEIVED',
                        title='Payment Received',
                        message=f'Your payment of {payment.amount} {payment.currency} has been received.',
                        data={'payment_id': payment.id},
                    )
            except Payment.DoesNotExist:
                pass

        elif event.type == 'payment_intent.payment_failed':
            intent = event.data.object
            try:
                payment = Payment.objects.get(transaction_id=intent.id)
                payment.status = 'FAILED'
                payment.save(update_fields=['status'])
            except Payment.DoesNotExist:
                pass

        return success_response(message='Webhook processed.')


class PaymentRefundView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizer]

    def post(self, request, payment_id):
        try:
            payment = Payment.objects.select_related('registration').get(id=payment_id)
            if payment.status != 'COMPLETED':
                return error_response(message='Only completed payments can be refunded.')

            refund_amount = request.data.get('amount', payment.amount)
            if payment.method == 'STRIPE' and payment.transaction_id:
                try:
                    stripe.Refund.create(
                        payment_intent=payment.transaction_id,
                        amount=int(Decimal(refund_amount) * 100),
                    )
                except stripe.error.StripeError as e:
                    return error_response(message=str(e))

            payment.status = 'REFUNDED' if refund_amount == payment.amount else 'PARTIALLY_REFUNDED'
            payment.refund_amount = refund_amount
            payment.refunded_at = timezone.now()
            payment.save(update_fields=['status', 'refund_amount', 'refunded_at'])

            if payment.status == 'REFUNDED':
                payment.registration.payment_status = 'REFUNDED'
            else:
                payment.registration.payment_status = 'PARTIALLY_PAID'
            payment.registration.save(update_fields=['payment_status'])

            return success_response(data=PaymentSerializer(payment).data, message='Refund processed.')
        except Payment.DoesNotExist:
            return error_response(message='Payment not found.', status_code=status.HTTP_404_NOT_FOUND)


class PaymentHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        payments = Payment.objects.filter(registration__user=request.user).select_related('registration')
        serializer = PaymentSerializer(payments, many=True)
        return success_response(data=serializer.data)


class EventRevenueView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizer]

    def get(self, request, event_id):
        from apps.events.models import Event
        try:
            event = Event.objects.get(id=event_id)
            if request.user.role != 'ADMIN' and event.organizer != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)

        payments = Payment.objects.filter(registration__event=event)
        total = payments.filter(status='COMPLETED').aggregate(total=models.Sum('amount'))['total'] or 0
        refunded = payments.filter(status='REFUNDED').aggregate(total=models.Sum('refund_amount'))['total'] or 0

        return success_response(data={
            'event': event.name,
            'total_revenue': str(total),
            'total_refunded': str(refunded),
            'net_revenue': str(total - refunded),
            'total_payments': payments.count(),
            'completed_payments': payments.filter(status='COMPLETED').count(),
            'pending_payments': payments.filter(status='PENDING').count(),
        })


class InvoiceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, payment_id):
        try:
            payment = Payment.objects.select_related('registration__event', 'registration__user').get(id=payment_id)
            if payment.registration.user != request.user and request.user.role != 'ADMIN':
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)

            html = f"""
            <html><head><style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                h1 {{ color: #333; }}
                table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #4CAF50; color: white; }}
            </style></head><body>
                <h1>Invoice</h1>
                <p><strong>Payment ID:</strong> {payment.id}</p>
                <p><strong>Event:</strong> {payment.registration.event.name}</p>
                <p><strong>Date:</strong> {payment.created_at.strftime('%Y-%m-%d')}</p>
                <table>
                    <tr><th>Description</th><th>Amount</th></tr>
                    <tr><td>Registration Fee - {payment.registration.event.name}</td><td>{payment.amount} {payment.currency}</td></tr>
                </table>
                <p><strong>Status:</strong> {payment.status}</p>
            </body></html>
            """
            from weasyprint import HTML
            pdf = HTML(string=html).write_pdf()
            from django.http import HttpResponse
            response = HttpResponse(pdf, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="invoice_{payment.id}.pdf"'
            return response
        except Payment.DoesNotExist:
            return error_response(message='Payment not found.', status_code=status.HTTP_404_NOT_FOUND)
