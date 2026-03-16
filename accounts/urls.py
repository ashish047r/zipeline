from django.urls import path
from .views import SignupView, ActivateAccountView, LoginView, ForgotPasswordView, ResetPasswordView, LogoutView, GetUserInfoView, GetApiKeyAccessView, CreateUserWithApiKeyView
from .integrations import IntegrationsStatusView
from rest_framework_simplejwt.views import TokenRefreshView


urlpatterns = [
    path("signup/", SignupView.as_view(), name="signup"),
    path("activate/<uid>/<token>/", ActivateAccountView.as_view(), name="activate"),
    path("login/", LoginView.as_view(), name="login"),
    path("forgot-password/", ForgotPasswordView.as_view(), name="forgot-password"),
    path("reset-password/<uid>/<token>/", ResetPasswordView.as_view(), name="reset-password"),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('integrations-status/', IntegrationsStatusView.as_view(), name="integrations-status"),
    path('logout/', LogoutView.as_view(), name="logout"),
    path('get-user-info/', GetUserInfoView.as_view(), name="get-user-info"),
    path('api-key-access/', GetApiKeyAccessView.as_view(), name="api-key-access"),
    path('create-user/', CreateUserWithApiKeyView.as_view(), name="create-user"),
]
