from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None:
        custom_response = {
            'success': False,
            'data': None,
            'message': response.data.get('detail', str(exc)) if isinstance(response.data, dict) else str(response.data),
            'errors': response.data if isinstance(response.data, dict) else None,
        }
        response.data = custom_response
    else:
        custom_response = {
            'success': False,
            'data': None,
            'message': str(exc),
            'errors': None,
        }
        response = Response(custom_response, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return response
