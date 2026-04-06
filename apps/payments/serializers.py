from rest_framework import serializers
from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    registration_event = serializers.CharField(source='registration.event.name', read_only=True)
    registration_user = serializers.CharField(source='registration.user.email', read_only=True)

    class Meta:
        model = Payment
        fields = ('id', 'registration', 'registration_event', 'registration_user', 'amount', 'currency', 'method', 'transaction_id', 'provider', 'status', 'paid_at', 'refunded_at', 'refund_amount', 'metadata', 'created_at')
        read_only_fields = ('id', 'transaction_id', 'paid_at', 'refunded_at', 'created_at')


class PaymentCreateSerializer(serializers.Serializer):
    registration_id = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    currency = serializers.CharField(default='USD')
    method = serializers.ChoiceField(choices=['STRIPE', 'PAYPAL', 'MANUAL'], default='STRIPE')
