import requests
from django.http import JsonResponse
from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from urllib.parse import urlencode
from django.conf import settings
from .models import SlackIntegration
from accounts.models import ZipelineApiKey
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
import json

SLACK_CLIENT_ID = getattr(settings, 'SLACK_CLIENT_ID', None)
SLACK_CLIENT_SECRET = getattr(settings, 'SLACK_CLIENT_SECRET', None)
SLACK_REDIRECT_URI = getattr(settings, 'SLACK_REDIRECT_URI', settings.REDIRECT_URI)


class GetUrlView(APIView):
    """Get Slack OAuth authorization URL"""
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    
    def get(self, request):
        if not SLACK_CLIENT_ID:
            return Response(
                {"error": "Slack Client ID not configured"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        slack_oauth_url = "https://slack.com/oauth/v2/authorize"
        
        # Parameters for OAuth redirect
        params = {
            'client_id': SLACK_CLIENT_ID,
            'scope': 'users:read,chat:write,channels:read,groups:read,im:read,mpim:read',  # Required scopes
            'redirect_uri': SLACK_REDIRECT_URI,
        }
        
        authorization_url = f"{slack_oauth_url}?{urlencode(params)}"
        
        return Response(
            {"authorization_url": authorization_url},
            status=status.HTTP_200_OK
        )


class GetTokenView(APIView):
    """Handle Slack OAuth callback and save access token"""
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    
    def post(self, request):
        user = request.user
        if not user or not user.is_authenticated:
            return Response(
                {"detail": "Valid access token required."},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        code = request.data.get("code")
        if not code:
            return Response(
                {"error": "Missing authorization code"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Exchange the authorization code for an access token
        token_url = "https://slack.com/api/oauth.v2.access"
        
        payload = {
            'client_id': SLACK_CLIENT_ID,
            'client_secret': SLACK_CLIENT_SECRET,
            'code': code,
            'redirect_uri': SLACK_REDIRECT_URI,
        }
        
        # Post request to exchange the code for an access token
        response = requests.post(token_url, data=payload)
        
        if response.status_code != 200:
            return Response(
                {"error": "Failed to obtain access token"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        # Parse the response
        data = response.json()
        
        if not data.get('ok'):
            return Response(
                {"error": data.get('error', 'Unknown error')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        # Get the access token and workspace info
        access_token = data.get('access_token')
        team_info = data.get('team', {})
        authed_user = data.get('authed_user', {})
        bot_user_id = data.get('bot_user_id', '')
        
        workspace_id = team_info.get('id', '')
        workspace_name = team_info.get('name', '')
        team_id = team_info.get('id', '')
        
        # Delete existing integration for this user if any
        SlackIntegration.objects.filter(user=user).delete()
        
        # Create new integration
        slack_integration = SlackIntegration.objects.create(
            user=user,
            access_token=access_token,
            workspace_id=workspace_id,
            workspace_name=workspace_name,
            team_id=team_id,
            bot_user_id=bot_user_id,
        )
        
        return Response({
            "message": "Slack connection saved successfully",
            "workspace_name": workspace_name,
            "connected": True
        }, status=status.HTTP_200_OK)


class ListChannelsView(APIView):
    """List all Slack channels for the connected workspace"""
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    
    def get(self, request):
        user = request.user
        if not user or not user.is_authenticated:
            return Response(
                {"detail": "Valid access token required."},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        try:
            slack_integration = SlackIntegration.objects.get(user=user)
        except SlackIntegration.DoesNotExist:
            return Response(
                {"error": "Slack integration not found. Please connect your Slack account first."},
                status=status.HTTP_404_NOT_FOUND
            )
        
        client = WebClient(token=slack_integration.access_token, timeout=30)
        
        try:
            # Get public channels
            public_channels_response = client.conversations_list(
                types="public_channel",
                exclude_archived=True,
                limit=1000
            )
            
            # Get private channels (if user has access)
            private_channels_response = client.conversations_list(
                types="private_channel",
                exclude_archived=True,
                limit=1000
            )
            
            # Combine results
            all_channels = public_channels_response.get('channels', []) + private_channels_response.get('channels', [])
            
            # Simplify channel list
            simple_list = [
                {"id": channel["id"], "name": channel["name"]}
                for channel in all_channels
            ]
            
            return Response({'channels': simple_list}, status=status.HTTP_200_OK)
        
        except SlackApiError as e:
            return Response(
                {"error": f"Slack API error: {e.response['error']}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DetachAccountView(APIView):
    """Detach/Delete Slack integration"""
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    
    def delete(self, request):
        user = request.user
        if not user or not user.is_authenticated:
            return Response(
                {"detail": "Valid access token required."},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        try:
            slack_integration = SlackIntegration.objects.get(user=user)
            slack_integration.delete()
            return Response(
                {"message": "Slack account detached successfully."},
                status=status.HTTP_200_OK
            )
        except SlackIntegration.DoesNotExist:
            return Response(
                {"error": "Slack integration not found."},
                status=status.HTTP_404_NOT_FOUND
            )


class GetCredentialsView(APIView):
    """Get Slack credentials using API key (for external access)"""
    permission_classes = []  # Allow any user with API key
    authentication_classes = []
    
    def get(self, request):
        # Get API key from header 'X-API-KEY'
        token = request.headers.get("X-API-KEY")
        if not token:
            return Response(
                {"error": "API key missing"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        try:
            zp_obj = ZipelineApiKey.objects.get(api_key=token)
            # Check if API key has access to Slack integration
            if not zp_obj.has_integration_access('slack'):
                return Response(
                    {"error": "API key does not have access to Slack integration"},
                    status=status.HTTP_403_FORBIDDEN
                )
            slack_obj = SlackIntegration.objects.get(user=zp_obj.user)
        except ZipelineApiKey.DoesNotExist:
            return Response(
                {"error": "Invalid API key"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        except SlackIntegration.DoesNotExist:
            return Response(
                {"error": "Slack integration not found for user"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        data = {
            "access_token": slack_obj.access_token,
            "workspace_id": slack_obj.workspace_id,
            "workspace_name": slack_obj.workspace_name,
            "team_id": slack_obj.team_id,
            "bot_user_id": slack_obj.bot_user_id,
        }
        
        return Response(data, status=status.HTTP_200_OK)


class SendTestMessageView(APIView):
    """Send a test message to a Slack channel"""
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    
    def post(self, request):
        user = request.user
        if not user or not user.is_authenticated:
            return Response(
                {"detail": "Valid access token required."},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        try:
            slack_integration = SlackIntegration.objects.get(user=user)
        except SlackIntegration.DoesNotExist:
            return Response(
                {"error": "Slack integration not found. Please connect your Slack account first."},
                status=status.HTTP_404_NOT_FOUND
            )
        
        channel = request.data.get("channel")
        message = request.data.get("message", "Test message from Zipeline")
        
        if not channel:
            return Response(
                {"error": "Channel is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        client = WebClient(token=slack_integration.access_token, timeout=30)
        
        try:
            # Try to join the channel first (if it's a public channel)
            try:
                client.conversations_join(channel=channel)
            except:
                pass  # Channel might be private or already joined
            
            # Send the message
            response = client.chat_postMessage(
                channel=channel,
                text=message
            )
            
            return Response({
                "message": "Test message sent successfully",
                "ts": response.get("ts")
            }, status=status.HTTP_200_OK)
        
        except SlackApiError as e:
            return Response(
                {"error": f"Slack API error: {e.response['error']}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
