import pytest
from unittest.mock import patch, MagicMock
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model

User = get_user_model()


class TestSoftDelete(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def test_soft_delete(self):
        pk = self.user.pk
        self.user.delete()
        
        assert self.user.is_deleted is True
        assert self.user.deleted_at is not None
        
        with pytest.raises(User.DoesNotExist):
            User.objects.get(pk=pk)
        
        user_restored = User.all_objects.get(pk=pk)
        assert user_restored.is_deleted is True
        
        user_restored.restore()
        user_found = User.objects.get(pk=pk)
        assert user_found.is_deleted is False


class TestCircuitBreaker(TestCase):
    def test_circuit_breaker_initialization(self):
        from core.circuit_breaker import CircuitBreaker
        
        CircuitBreaker._breakers = {}
        
        breaker = CircuitBreaker.get_breaker('test_service')
        assert breaker is not None
        assert breaker.current_state.name == 'CLOSED'

    def test_circuit_breaker_call(self):
        from core.circuit_breaker import CircuitBreaker
        
        CircuitBreaker._breakers = {}
        
        def test_func():
            return 'success'
        
        result = CircuitBreaker.call('test_service2', test_func)
        assert result == 'success'

    def test_circuit_breaker_status(self):
        from core.circuit_breaker import CircuitBreaker
        
        CircuitBreaker._breakers = {}
        
        status = CircuitBreaker.get_status('nonexistent')
        assert status['state'] == 'NOT_INITIALIZED'


class TestIdempotency(TestCase):
    def test_idempotency_key_generation(self):
        from core.idempotency import idempotent_key
        
        call_count = 0
        
        @idempotent_key()
        def test_func():
            nonlocal call_count
            call_count += 1
            return 'result'
        
        result1 = test_func()
        result2 = test_func()
        
        assert call_count == 1
        assert result1 == result2


class TestWebhook(TestCase):
    def test_webhook_subscription_creation(self):
        from core.webhooks import WebhookSubscription
        
        subscription = WebhookSubscription.objects.create(
            url='https://example.com/webhook',
            event_types=['event.created', 'event.updated'],
            secret='test_secret'
        )
        
        assert subscription.pk is not None
        assert subscription.is_active is True

    def test_webhook_event_creation(self):
        from core.webhooks import WebhookEvent
        
        event = WebhookEvent.objects.create(
            event_type='event.created',
            payload={'event_id': 1, 'name': 'Test Event'}
        )
        
        assert event.pk is not None
        assert event.is_delivered is False


class TestOutbox(TestCase):
    def test_outbox_message_creation(self):
        from core.outbox import OutboxMessage
        
        message = OutboxMessage.objects.create(
            message_type='email',
            event_type='send',
            payload={'to': 'test@example.com', 'subject': 'Test'}
        )
        
        assert message.pk is not None
        assert message.is_processed is False

    def test_outbox_message_retry(self):
        from core.outbox import OutboxMessage
        
        message = OutboxMessage.objects.create(
            message_type='email',
            event_type='send',
            payload={'to': 'test@example.com', 'subject': 'Test'}
        )
        
        message.mark_failed('Test error')
        assert message.retry_count == 1
        assert message.can_retry is True


class TestSSE(TestCase):
    def test_sse_publisher(self):
        from core.sse import SSEPublisher, SSEManager
        
        message = SSEPublisher.publish(
            'test_channel',
            'test_event',
            {'data': 'test'}
        )
        
        assert 'event: test_event' in message
        assert 'data: test' in message

    def test_sse_manager_channels(self):
        from core.sse import SSEManager
        
        assert SSEManager.user_channel(1) == 'sse:user:1'
        assert SSEManager.event_channel(1) == 'sse:event:1'
        assert SSEManager.match_channel(1) == 'sse:match:1'


class TestServiceResult(TestCase):
    def test_service_result_ok(self):
        from services.base import ServiceResult
        
        result = ServiceResult.ok({'data': 'value'})
        assert result.success is True
        assert result.data == {'data': 'value'}

    def test_service_result_error(self):
        from services.base import ServiceResult
        
        result = ServiceResult.error('Error message')
        assert result.success is False
        assert result.error == 'Error message'


class TestWebhookEmitter(TestCase):
    def test_webhook_manager_register(self):
        from core.webhooks import WebhookManager
        
        called = False
        
        def handler(payload):
            nonlocal called
            called = True
        
        WebhookManager.register('test.event', handler)
        
        assert 'test.event' in WebhookManager._handlers
