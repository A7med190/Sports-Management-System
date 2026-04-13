from typing import Optional, List
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from apps.events.models import Event, Category
from apps.registrations.models import Registration
from apps.payments.models import Payment
from .base import BaseService


class RegistrationService(BaseService):
    def create_registration(self, event_id: int, user_id: int, category_id: Optional[int] = None, team_id: Optional[int] = None):
        self.clear_errors()

        try:
            event = Event.objects.get(pk=event_id)
        except Event.DoesNotExist:
            self.add_error('Event not found')
            return self.to_result()

        if not event.can_register():
            self.add_error('Registration is not open for this event')
            return self.to_result()

        if event.is_full():
            self.add_error('Event is full')
            return self.to_result()

        if Registration.objects.filter(event=event, user_id=user_id).exists():
            self.add_error('Already registered for this event')
            return self.to_result()

        with transaction.atomic():
            registration = Registration.objects.create(
                event=event,
                user_id=user_id,
                category_id=category_id,
                team_id=team_id,
                status='PENDING'
            )

        return self.to_result(registration)

    def approve_registration(self, registration_id: int):
        self.clear_errors()

        try:
            registration = Registration.objects.select_for_update().get(pk=registration_id)
        except Registration.DoesNotExist:
            self.add_error('Registration not found')
            return self.to_result()

        if registration.status != 'PENDING':
            self.add_error(f'Cannot approve registration with status {registration.status}')
            return self.to_result()

        event = registration.event
        if event.is_full():
            self.add_error('Event is full')
            return self.to_result()

        with transaction.atomic():
            registration.status = 'APPROVED'
            registration.save(update_fields=['status'])
            event.current_participants += 1
            event.save(update_fields=['current_participants'])

        return self.to_result(registration)

    def cancel_registration(self, registration_id: int, reason: str = ''):
        self.clear_errors()

        try:
            registration = Registration.objects.select_for_update().get(pk=registration_id)
        except Registration.DoesNotExist:
            self.add_error('Registration not found')
            return self.to_result()

        if registration.status == 'CANCELLED':
            self.add_error('Registration is already cancelled')
            return self.to_result()

        with transaction.atomic():
            old_status = registration.status
            registration.status = 'CANCELLED'
            registration.cancelled_at = timezone.now()
            registration.cancellation_reason = reason
            registration.save(update_fields=['status', 'cancelled_at', 'cancellation_reason'])

            if old_status == 'APPROVED':
                event = registration.event
                event.current_participants = max(0, event.current_participants - 1)
                event.save(update_fields=['current_participants'])

        return self.to_result(registration)


class PaymentService(BaseService):
    def process_payment(self, registration_id: int, amount: float, method: str = 'STRIPE'):
        self.clear_errors()

        try:
            registration = Registration.objects.get(pk=registration_id)
        except Registration.DoesNotExist:
            self.add_error('Registration not found')
            return self.to_result()

        if hasattr(registration, 'payment'):
            self.add_error('Payment already exists for this registration')
            return self.to_result()

        with transaction.atomic():
            payment = Payment.objects.create(
                registration=registration,
                amount=amount,
                method=method,
                status='PENDING'
            )

            registration.payment_status = 'PAID'
            registration.save(update_fields=['payment_status'])

        return self.to_result(payment)

    def refund_payment(self, payment_id: int, amount: Optional[float] = None):
        self.clear_errors()

        try:
            payment = Payment.objects.select_for_update().get(pk=payment_id)
        except Payment.DoesNotExist:
            self.add_error('Payment not found')
            return self.to_result()

        if payment.status != 'COMPLETED':
            self.add_error('Can only refund completed payments')
            return self.to_result()

        refund_amount = amount or float(payment.amount)
        if refund_amount > float(payment.amount):
            self.add_error('Refund amount exceeds payment amount')
            return self.to_result()

        with transaction.atomic():
            payment.refund_amount = refund_amount
            payment.status = 'REFUNDED' if refund_amount == float(payment.amount) else 'PARTIALLY_REFUNDED'
            payment.refunded_at = timezone.now()
            payment.save()

        return self.to_result(payment)


class EventService(BaseService):
    def update_event_status(self, event_id: int, new_status: str):
        self.clear_errors()

        try:
            event = Event.objects.get(pk=event_id)
        except Event.DoesNotExist:
            self.add_error('Event not found')
            return self.to_result()

        try:
            event.transition_to(new_status)
        except ValidationError as e:
            self.add_error(str(e))
            return self.to_result()

        return self.to_result(event)
