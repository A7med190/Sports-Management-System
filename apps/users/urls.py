from django.urls import path
from .views import (
    RegisterView,
    EmailVerifyView,
    ResendVerificationView,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    ChangePasswordView,
    ProfileRetrieveView,
    ProfileUpdateView,
    AvatarUploadView,
    UserListView,
    UserRetrieveView,
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('verify-email/', EmailVerifyView.as_view(), name='verify-email'),
    path('resend-verification/', ResendVerificationView.as_view(), name='resend-verification'),
    path('password-reset/', PasswordResetRequestView.as_view(), name='password-reset'),
    path('password-reset/confirm/', PasswordResetConfirmView.as_view(), name='password-reset-confirm'),
    path('change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('profile/', ProfileRetrieveView.as_view(), name='profile-retrieve'),
    path('profile/update/', ProfileUpdateView.as_view(), name='profile-update'),
    path('avatar/upload/', AvatarUploadView.as_view(), name='avatar-upload'),
    path('users/', UserListView.as_view(), name='user-list'),
    path('users/<int:user_id>/', UserRetrieveView.as_view(), name='user-retrieve'),
]
