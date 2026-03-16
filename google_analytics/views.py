import hashlib
import os

from google_auth_oauthlib.flow import Flow
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated
from .models import GoogleAnalyticsProject

from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException
from accounts.models import ZipelineApiKey


GOOGLE_CLIENT_SECRET_PATH = settings.GOOGLE_CLIENT_SECRET_PATH
GOOGLE_CLIENT_ID = settings.GOOGLE_CLIENT_ID
GOOGLE_CLIENT_SECRET = settings.GOOGLE_CLIENT_SECRET

# ------------------ SIGNUP ------------------
class GetUrlView(APIView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    def get(self, request):
        client_secrets_path = GOOGLE_CLIENT_SECRET_PATH

        scopes = [
            'https://www.googleapis.com/auth/analytics.readonly',
        ]

        flow = Flow.from_client_secrets_file(client_secrets_path, scopes=scopes) 
        flow.redirect_uri = settings.REDIRECT_URI
        passthrough_val = hashlib.sha256(os.urandom(1024)).hexdigest()

        authorization_url, state = flow.authorization_url(
            access_type='offline',
            state=passthrough_val,
            prompt='consent',
            include_granted_scopes='false',
        )

        return Response({"authorization_url": authorization_url, "passthrough_val": passthrough_val}, status=status.HTTP_200_OK)


# ------------------ GET TOKEN ------------------


class GetTokenView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth

    def post(self, request):
        # The user is extracted by JWTAuthentication and available as request.user
        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)

        google_access_code = request.data.get("google_access_code")

        client_secrets_path = GOOGLE_CLIENT_SECRET_PATH
        scopes = [
            'https://www.googleapis.com/auth/analytics.readonly',
        ]

        flow = Flow.from_client_secrets_file(client_secrets_path, scopes=scopes)
        flow.redirect_uri = settings.REDIRECT_URI
        flow.fetch_token(code=google_access_code)
        refresh_token = flow.credentials.refresh_token


        google_token = GoogleAnalyticsProject.objects.create(
                refresh_token=refresh_token,
                user=user
            )
        google_token.save()

        # Optionally respond with the authenticated user info
        return Response({
            "connected": True,
            "user": user.username,
        }, status=status.HTTP_200_OK)


class ConnectAccountView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth

    def post(self, request):

        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)

        customer_id = request.data.get("customer_id")
        customer_name = request.data.get("customer_name")

        gt_obj = GoogleAnalyticsProject.objects.get(user=user)
        gt_obj.customer_id = customer_id
        gt_obj.customer_name = customer_name
        gt_obj.save()  

        return Response({"message": "Customer ID attached successfully."}, status=status.HTTP_200_OK)



class DetachAccountView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth
    
    def get(self, request):
        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)
        gt_obj = GoogleAnalyticsProject.objects.get(user=user)
        gt_obj.delete()
        return Response({"message": "Customer ID detached successfully."}, status=status.HTTP_200_OK)


class ListClientsView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth

    def get(self, request):


        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)


        gt_obj = GoogleAnalyticsProject.objects.get(user=user)
        refresh_token = gt_obj.refresh_token

        if not all([GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, refresh_token]):
            raise ValueError("Missing required credentials")

        try:
            # Create credentials from refresh token
            creds = Credentials(
                token=None,
                refresh_token=refresh_token,
                client_id=GOOGLE_CLIENT_ID,
                client_secret=GOOGLE_CLIENT_SECRET,
                scopes=["https://www.googleapis.com/auth/analytics.readonly"],
                token_uri="https://oauth2.googleapis.com/token"
            )

            analytics_admin = build('analyticsadmin', 'v1alpha', credentials=creds)
            accounts = analytics_admin.accounts().list().execute()
            
            properties_data = []
            
            if 'accounts' in accounts:
                for account in accounts['accounts']:
                    account_id = account['name'].split('/')[1]
                    
                    properties_response = analytics_admin.properties().list(
                        filter=f"parent:accounts/{account_id}"
                    ).execute()
                    
                    if 'properties' in properties_response:
                        for property in properties_response['properties']:
                            properties_data.append({
                                "description": property.get('displayName', 'No display name'),
                                "property_id": property['name'].split('/')[1]
                            })

            return Response(properties_data, status=status.HTTP_200_OK)
                
        except Exception as ex:
            print(f'Error occurred: {str(ex)}')
            raise


class GetCredentialsView(APIView):
    permission_classes = [AllowAny]  # Allow any
    authentication_classes = []      # No built-in auth

    def get(self, request):
        # Get simple API key from header
        token = request.headers.get("X-API-KEY")
        if not token:
            return Response(
                {"error": "API key missing"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            zp_obj = ZipelineApiKey.objects.get(api_key=token)
            # Check if API key has access to Google Analytics integration
            if not zp_obj.has_integration_access('google_analytics'):
                return Response(
                    {"error": "API key does not have access to Google Analytics integration"},
                    status=status.HTTP_403_FORBIDDEN,
                )
            gt_obj = GoogleAnalyticsProject.objects.get(user=zp_obj.user)
        except ZipelineApiKey.DoesNotExist:
            return Response(
                {"error": "Invalid API key"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        except GoogleAnalyticsProject.DoesNotExist:
            return Response(
                {"error": "Google Analytics project not found for user"},
                status=status.HTTP_404_NOT_FOUND,
            )

        data = {
            "refresh_token": gt_obj.refresh_token,
            "customer_id": gt_obj.customer_id,
            "customer_name": gt_obj.customer_name,
        }

        return Response(data, status=status.HTTP_200_OK)


