from typing import Dict, Any, Optional, List
from django.conf import settings

import requests
from core.circuit_breaker import circuit_breaker


class ExternalAPIClient:
    def __init__(self, base_url: str, api_key: str = None, timeout: int = 30):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.timeout = timeout
        self.session = requests.Session()
        if api_key:
            self.session.headers.update({'Authorization': f'Bearer {api_key}'})

    @circuit_breaker('external_api', fail_max=5, reset_timeout=60)
    def get(self, endpoint: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        url = f'{self.base_url}/{endpoint.lstrip("/")}'
        response = self.session.get(url, params=params, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    @circuit_breaker('external_api', fail_max=5, reset_timeout=60)
    def post(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        url = f'{self.base_url}/{endpoint.lstrip("/")}'
        response = self.session.post(url, json=data, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    @circuit_breaker('external_api', fail_max=5, reset_timeout=60)
    def put(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        url = f'{self.base_url}/{endpoint.lstrip("/")}'
        response = self.session.put(url, json=data, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    @circuit_breaker('external_api', fail_max=5, reset_timeout=60)
    def delete(self, endpoint: str) -> Dict[str, Any]:
        url = f'{self.base_url}/{endpoint.lstrip("/")}'
        response = self.session.delete(url, timeout=self.timeout)
        response.raise_for_status()
        return response.json()


class StripeClient(ExternalAPIClient):
    def __init__(self, api_key: str = None):
        base_url = 'https://api.stripe.com/v1'
        super().__init__(base_url, api_key)
        self.session.headers.update({'Stripe-Version': '2024-04-10'})

    def create_payment_intent(self, amount: int, currency: str = 'usd', metadata: Optional[Dict] = None):
        data = {'amount': amount, 'currency': currency}
        if metadata:
            data['metadata'] = metadata
        return self.post('payment_intents', data)

    def retrieve_payment_intent(self, payment_intent_id: str):
        return self.get(f'payment_intents/{payment_intent_id}')

    def create_refund(self, payment_intent_id: str, amount: Optional[int] = None):
        data = {'payment_intent': payment_intent_id}
        if amount:
            data['amount'] = amount
        return self.post('refunds', data)


class NotificationService:
    def __init__(self):
        self.channel_layer = None

    def send_notification(self, user_id: int, notification_type: str, data: Dict[str, Any]):
        from core.sse import SSEManager
        from channels.layers import get_channel_layer
        from asgiref.sync import async_to_sync

        channel_layer = get_channel_layer()
        channel_name = SSEManager.user_channel(user_id)
        
        async_to_sync(channel_layer.group_send)(
            f'user_{user_id}',
            {
                'type': 'notification_message',
                'data': {
                    'notification_type': notification_type,
                    'data': data
                }
            }
        )

    def broadcast_to_event(self, event_id: int, event_type: str, data: Dict[str, Any]):
        from core.sse import SSEManager
        from channels.layers import get_channel_layer
        from asgiref.sync import async_to_sync

        channel_layer = get_channel_layer()
        
        async_to_sync(channel_layer.group_send)(
            f'event_{event_id}',
            {
                'type': 'event_update',
                'data': {
                    'event_type': event_type,
                    'data': data
                }
            }
        )

    def broadcast_to_match(self, match_id: int, event_type: str, data: Dict[str, Any]):
        from channels.layers import get_channel_layer
        from asgiref.sync import async_to_sync

        channel_layer = get_channel_layer()
        
        async_to_sync(channel_layer.group_send)(
            f'match_{match_id}',
            {
                'type': 'match_update',
                'data': {
                    'event_type': event_type,
                    'data': data
                }
            }
        )
