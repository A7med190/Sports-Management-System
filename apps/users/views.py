import uuid
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser

from .serializers import (
    UserCreateSerializer,
    UserSerializer,
    UserListSerializer,
    ProfileSerializer,
    PasswordChangeSerializer,
    PasswordResetSerializer,
    PasswordResetConfirmSerializer,
)
from .models import Profile
from core.responses import success_response, error_response
from core.permissions import IsAdmin

User = get_user_model()


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = 'login'

    def post(self, request):
        serializer = UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        Profile.objects.create(user=user)

        verification_token = str(uuid.uuid4())
        user.profile.verification_token = verification_token
        user.profile.save(update_fields=['verification_token'])

        verification_link = f"{settings.DEFAULT_FROM_EMAIL}/api/v1/auth/verify-email/?token={verification_token}"
        send_mail(
            subject='Verify your email',
            message=f'Click the link to verify your email: {verification_link}',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )

        return success_response(
            data=UserSerializer(user).data,
            message='Registration successful. Please check your email to verify your account.',
            status_code=status.HTTP_201_CREATED,
        )


class EmailVerifyView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        token = request.query_params.get('token')
        if not token:
            return error_response(message='Token is required.')

        try:
            profile = Profile.objects.get(verification_token=token)
            profile.user.is_verified = True
            profile.user.save(update_fields=['is_verified'])
            profile.verification_token = None
            profile.save(update_fields=['verification_token'])
            return success_response(message='Email verified successfully.')
        except Profile.DoesNotExist:
            return error_response(message='Invalid or expired token.', status_code=status.HTTP_400_BAD_REQUEST)


class ResendVerificationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.is_verified:
            return error_response(message='Email is already verified.')

        verification_token = str(uuid.uuid4())
        request.user.profile.verification_token = verification_token
        request.user.profile.save(update_fields=['verification_token'])

        verification_link = f"{settings.DEFAULT_FROM_EMAIL}/api/v1/auth/verify-email/?token={verification_token}"
        send_mail(
            subject='Verify your email',
            message=f'Click the link to verify your email: {verification_link}',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[request.user.email],
            fail_silently=True,
        )

        return success_response(message='Verification email sent.')


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = 'login'

    def post(self, request):
        serializer = PasswordResetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            user = User.objects.get(email=serializer.validated_data['email'])
            reset_token = str(uuid.uuid4())
            user.profile.reset_token = reset_token
            user.profile.reset_token_expires = timezone.now() + timedelta(hours=1)
            user.profile.save(update_fields=['reset_token', 'reset_token_expires'])

            reset_link = f"/api/v1/auth/password-reset/confirm/?token={reset_token}"
            send_mail(
                subject='Password Reset Request',
                message=f'Click the link to reset your password: {reset_link}',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
            return success_response(message='Password reset email sent.')
        except User.DoesNotExist:
            return success_response(message='If the email exists, a reset link has been sent.')


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            profile = Profile.objects.get(
                reset_token=serializer.validated_data['token'],
                reset_token_expires__gt=timezone.now(),
            )
            profile.user.set_password(serializer.validated_data['new_password'])
            profile.user.save(update_fields=['password'])
            profile.reset_token = None
            profile.reset_token_expires = None
            profile.save(update_fields=['reset_token', 'reset_token_expires'])
            return success_response(message='Password reset successfully.')
        except Profile.DoesNotExist:
            return error_response(message='Invalid or expired token.', status_code=status.HTTP_400_BAD_REQUEST)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request):
        serializer = PasswordChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if not request.user.check_password(serializer.validated_data['old_password']):
            return error_response(message='Old password is incorrect.', status_code=status.HTTP_400_BAD_REQUEST)

        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save(update_fields=['password'])
        return success_response(message='Password changed successfully.')


class ProfileRetrieveView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        serializer = ProfileSerializer(profile)
        return success_response(data=serializer.data)


class ProfileUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        serializer = ProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message='Profile updated successfully.')


class AvatarUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        if 'avatar' not in request.FILES:
            return error_response(message='No avatar file provided.')

        request.user.avatar = request.FILES['avatar']
        request.user.save(update_fields=['avatar'])
        return success_response(
            data={'avatar': request.user.avatar.url},
            message='Avatar uploaded successfully.',
        )


class UserListView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        users = User.objects.all()
        search = request.query_params.get('search')
        if search:
            users = users.filter(email__icontains=search) | users.filter(username__icontains=search)

        role = request.query_params.get('role')
        if role:
            users = users.filter(role=role)

        serializer = UserListSerializer(users, many=True)
        return success_response(data=serializer.data)


class UserRetrieveView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, user_id):
        try:
            user = User.objects.get(id=user_id)
            serializer = UserSerializer(user)
            return success_response(data=serializer.data)
        except User.DoesNotExist:
            return error_response(message='User not found.', status_code=status.HTTP_404_NOT_FOUND)
