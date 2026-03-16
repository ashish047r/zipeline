import secrets
import string

from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken, TokenError
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated

from django.core.mail import send_mail
from django.conf import settings
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib.auth.tokens import default_token_generator
from django.utils.html import escape
from django.contrib.auth.models import User



from .models import ZipelineApiKey, Integration

# ------------------ SIGNUP ------------------
class SignupView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    def post(self, request):
        username = request.data.get("username")
        password = request.data.get("password")

        if not username or not password:
            return Response({"error": "All fields are required"}, status=400)

        if User.objects.filter(username=username).exists():
            return Response({"error": "Username already exists"}, status=400)

        user = User.objects.create_user(username=username, password=password, is_active=False)

        # Generate activation link
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        activation_link = f"{settings.PUBLIC_BASE_URL}/activate/{uid}/{token}/"

        subject = "Welcome to Zipeline! Activate your account"
        plain_message = (
            f"Hi,\n\nWelcome to Zipeline!\nPlease activate your account using the following link:\n{activation_link}\n\nThank you!"
        )
        html_message = f"""
        <html>
        <body style="font-family: Arial, sans-serif;">
            <h2>Welcome to Zipeline!</h2>
            <p>Hi,<br>
            Thank you for signing up. Please activate your account by clicking the button below:</p>
            <p>
            <a href="{escape(activation_link)}" style="
                background-color: #4CAF50;
                color: white;
                padding: 12px 24px;
                text-decoration: none;
                display: inline-block;
                border-radius: 6px;
                font-weight: bold;">
                Activate Account
            </a>
            </p>
            <p>If the button does not work, copy and paste this link into your browser:</p>
            <p>{escape(activation_link)}</p>
            <br>
            <p>Cheers,<br>Zipeline Team</p>
        </body>
        </html>
        """

        send_mail(
            subject,
            plain_message,
            settings.EMAIL_HOST_USER,
            [username],
            html_message=html_message,
        )

        return Response({"message": "Check your email to activate account"}, status=201)


# ------------------ ACTIVATE ACCOUNT ------------------
class ActivateAccountView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    def get(self, request, uid, token):
        try:
            uid = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            return Response({"error": "Invalid link"}, status=400)

        if default_token_generator.check_token(user, token):
            user.is_active = True
            user.save()

            if not ZipelineApiKey.objects.filter(user=user).exists():
                ZipelineApiKey.objects.create(user=user)
            return Response({"message": "Account activated successfully"})
        return Response({"error": "Activation link is invalid"}, status=400)


# ------------------ LOGIN (JWT) ------------------
class LoginSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["username"] = user.username
        return token

class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        # By default, response.data has access and refresh keys.
        # Add status field (True) to the response data:
        data = response.data
 
        # Get the user instance from the validated serializer data
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.user

        # Get or create the ZipelineApiKey associated with the user
        from accounts.models import ZipelineApiKey
        zp_obj, created = ZipelineApiKey.objects.get_or_create(user=user)
        data["zipeline_api_key"] = zp_obj.api_key

        response.data = data
        return response

 

# ------------------ FORGOT PASSWORD ------------------
class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    def post(self, request):
        email = request.data.get("username")
        if not email:
            return Response({"error": "Email is required"}, status=400)

        try:
            user = User.objects.get(username=email)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=404)

        # Generate reset link
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        reset_link = f"{settings.PUBLIC_BASE_URL}/reset-password/{uid}/{token}/"

        subject = "Reset Your Password"
        plain_message = (
            f"Hi,\n\nYou requested to reset your password. Please use the link below:\n{reset_link}\n\n"
            "If you didn't request this, please ignore this email.\n\nThanks!"
        )
        html_message = f"""
        <html>
          <body style="font-family: Arial, sans-serif;">
            <h2>Password Reset Request</h2>
            <p>Hi,</p>
            <p>You requested to reset your password. Please click the button below to proceed:</p>
            <p>
              <a href="{escape(reset_link)}" style="
                background-color: #f44336;
                color: white;
                padding: 12px 24px;
                text-decoration: none;
                display: inline-block;
                border-radius: 6px;
                font-weight: bold;">
                Reset Password
              </a>
            </p>
            <p>If the button doesn't work, copy and paste this link into your browser:</p>
            <p>{escape(reset_link)}</p>
            <br>
            <p>If you did not request a password reset, please ignore this email.</p>
            <p>Thanks,<br>YourSite Team</p>
          </body>
        </html>
        """

        send_mail(
            subject,
            plain_message,
            settings.EMAIL_HOST_USER,
            [email],
            html_message=html_message,
        )

        return Response({"message": "Password reset link sent"}, status=200)


# ------------------ RESET PASSWORD ------------------
class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    def post(self, request, uid, token):
        password = request.data.get("password")
        if not password:
            return Response({"error": "Password is required"}, status=400)

        try:
            uid = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            return Response({"error": "Invalid link"}, status=400)

        if default_token_generator.check_token(user, token):
            user.set_password(password)
            user.save()
            return Response({"message": "Password reset successful"})
        return Response({"error": "Invalid token"}, status=400)

class LogoutView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        # For JWT, logout is typically handled client-side by deleting the token.
        # Optionally, you can blacklist the refresh token if using SimpleJWT with blacklist app.
        refresh_token = request.data.get("refresh_token")
        if not refresh_token:
            return Response({"error": "Refresh token required"}, status=400)

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({"message": "Logout successful"}, status=200)
        except TokenError:
            return Response({"error": "Invalid or expired token"}, status=400)
        except Exception as e:
            return Response({"error": str(e)}, status=400)

class GetUserInfoView(APIView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    def get(self, request):
        user = request.user
        user_obj = User.objects.get(id=user.id)
        user_info = {
            "username": user_obj.username,
            "email": user_obj.email,
            "first_name": user_obj.first_name,
            "last_name": user_obj.last_name,
            "is_active": user_obj.is_active,
        }
        return Response({"user": user_info}, status=200)


# ------------------ GET API KEY ACCESS INFO ------------------
class GetApiKeyAccessView(APIView):
    """
    Get API key access information including role and allowed integrations.
    Uses X-API-KEY header for authentication.
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        # Get API key from header (support both X-API-KEY and x-api-key)
        token = request.headers.get("X-API-KEY") or request.headers.get("x-api-key")
        
        if not token:
            return Response(
                {"error": "API key missing. Please provide X-API-KEY header."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        try:
            zp_obj = ZipelineApiKey.objects.select_related('user').prefetch_related('allowed_integrations').get(api_key=token)
        except ZipelineApiKey.DoesNotExist:
            return Response(
                {"error": "Invalid API key"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Get all available integrations
        all_integrations = Integration.objects.filter(is_active=True).order_by('display_name')
        
        # Get allowed integrations for this API key
        allowed_integrations = zp_obj.allowed_integrations.filter(is_active=True)
        
        # Build response
        response_data = {
            "api_key": zp_obj.api_key[:8] + "..." + zp_obj.api_key[-4:],  # Partially masked for security
            "role": zp_obj.role,
            "has_all_access": zp_obj.role == 'admin',
            "user": {
                "username": zp_obj.user.username if zp_obj.user else None,
                "email": zp_obj.user.email if zp_obj.user else None,
            },
            "allowed_integrations": [
                {
                    "name": integration.name,
                    "display_name": integration.display_name,
                }
                for integration in allowed_integrations
            ],
            "all_available_integrations": [
                {
                    "name": integration.name,
                    "display_name": integration.display_name,
                    "has_access": integration in allowed_integrations or zp_obj.role == 'admin',
                }
                for integration in all_integrations
            ],
            "created_at": zp_obj.created_at.isoformat() if zp_obj.created_at else None,
            "updated_at": zp_obj.updated_at.isoformat() if zp_obj.updated_at else None,
        }

        return Response(response_data, status=status.HTTP_200_OK)


# ------------------ CREATE USER WITH API KEY ------------------
class CreateUserWithApiKeyView(APIView):
    """
    Create a new user with email and automatically generate API key with basic access.
    POST request with email, returns username and generated password.
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def generate_random_password(self, length=16):
        """Generate a secure random password"""
        # Use letters, digits, and some special characters
        characters = string.ascii_letters + string.digits + "!@#$%^&*"
        password = ''.join(secrets.choice(characters) for _ in range(length))
        return password

    def post(self, request):
        email = request.data.get("email")
        
        if not email:
            return Response(
                {"error": "Email is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate email format (basic check)
        if '@' not in email or '.' not in email.split('@')[-1]:
            return Response(
                {"error": "Invalid email format"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if user already exists
        if User.objects.filter(email=email).exists() or User.objects.filter(username=email).exists():
            return Response(
                {"error": "User with this email already exists"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Generate random password
            password = self.generate_random_password()
            
            # Create user with email as username
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                is_active=True  # Auto-activate the account
            )
            
            # Create ZipelineApiKey with basic role
            # The save() method will automatically assign default integrations
            api_key_obj = ZipelineApiKey.objects.create(
                user=user,
                role='basic'
            )
            
            # Response data
            response_data = {
                "message": "User created successfully",
                "username": user.username,
                "email": user.email,
                "password": password,  # Return password so it can be used immediately
                "api_key": api_key_obj.api_key,
                "role": api_key_obj.role,
                "has_api_key": True,
            }
            
            return Response(response_data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            # If user creation fails, try to clean up
            if User.objects.filter(username=email).exists():
                User.objects.filter(username=email).delete()
            
            return Response(
                {"error": f"Failed to create user: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )