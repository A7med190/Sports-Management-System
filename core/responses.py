from rest_framework.response import Response
from rest_framework import status


def success_response(data=None, message='Success', status_code=status.HTTP_200_OK):
    return Response({
        'success': True,
        'data': data,
        'message': message,
        'errors': None,
    }, status=status_code)


def error_response(message='Error', errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    return Response({
        'success': False,
        'data': None,
        'message': message,
        'errors': errors,
    }, status=status_code)
