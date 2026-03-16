import requests
from django.shortcuts import redirect
from django.http import HttpResponse, JsonResponse
from urllib.parse import urlencode
from .models import HubspotCrmProject
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from accounts.models import ZipelineApiKey

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated


import urllib.request
import urllib.parse
import json
import sys


HUBSPOT_CLIENT_ID = settings.HUBSPOT_CLIENT_ID
HUBSPOT_CLIENT_SECRET = settings.HUBSPOT_CLIENT_SECRET
HUBSPOT_REDIRECT_URI = settings.REDIRECT_URI




class GetUrlView(APIView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    def get(self, request):
        # The URL format is correct for initiating the HubSpot OAuth2 flow.
        # Let's break it down for clarity:
        #
        # https://app.hubspot.com/oauth/authorize
        #     ?client_id=622ecfcd-6fa2-4a32-9719-a1e2ae948619
        #     &redirect_uri=https%3A%2F%2Fmcp.zipeline.com%2Fintegrations
        #     &scope=oauth+forms+crm.objects.companies.read+crm.lists.read+crm.objects.deals.read+crm.objects.leads.read+crm.objects.contacts.read
        #     &optional_scope=marketing.campaigns.read
        #
        # This is a valid HubSpot OAuth URL:
        #  - client_id matches the settings
        #  - redirect_uri is percent-encoded
        #  - scopes are space-delimited and URL-encoded (+)
        #  - optional_scope parameter is valid
        #
        # You could alternatively build this URL dynamically, but as a hardcoded string, this is a correct and functional format.
        hubspot_oauth_url = "https://app.hubspot.com/oauth/authorize?client_id=622ecfcd-6fa2-4a32-9719-a1e2ae948619&redirect_uri=https%3A%2F%2Fmcp.zipeline.com%2Fintegrations&scope=oauth+forms+crm.objects.companies.read+crm.lists.read+crm.objects.deals.read+crm.objects.leads.read+crm.objects.contacts.read&optional_scope=marketing.campaigns.read"
        full_url = f"{hubspot_oauth_url}"
        return JsonResponse({"authorization_url": full_url})


def hubspot_save_token(code):

    if not code:
        return HttpResponse("Error: Missing code", status=400)
    
    # Exchange the authorization code for an access token
    token_url = "https://api.hubapi.com/oauth/v1/token"
    
    # Set the payload for the token request
    payload = {
        "grant_type": "authorization_code",
        "client_id": HUBSPOT_CLIENT_ID,
        "client_secret": HUBSPOT_CLIENT_SECRET,
        "redirect_uri": HUBSPOT_REDIRECT_URI,
        "code": code
    }

    # Send a POST request to get the access token
    response = requests.post(token_url, data=payload)
    if response.status_code != 200:
        return JsonResponse({"error": "Failed to obtain access token"}, status=500)
    
    # Get the access token and store it securely (e.g., in the session or database)
    data = response.json()

    access_token = data["access_token"]
    refresh_token = data.get("refresh_token", None)
        

    token_info_url = f"https://api.hubapi.com/oauth/v1/access-tokens/{access_token}"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }


    response = requests.get(token_info_url, headers=headers)
    token_data = response.json()
    customer_name = token_data.get('hub_domain')
    
    return  refresh_token , customer_name# Redirect to a success page or dashboard

class GetTokenView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth

    def post(self, request):
        # This function can be used to save the HubSpot connection details to your database
        # For example, you can save the access token and refresh token to a user's profile
        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON payload"}, status=400)


        code = data.get("code")
        refresh_token , customer_name = hubspot_save_token(code)

        HubspotCrmProject.objects.create(
            user = user,
            refresh_token=refresh_token,
            hubspot_name=customer_name
        )

        return Response({
            "connected": True,
            "hubspot_account_name": customer_name,
        }, status=status.HTTP_200_OK)
 



class DetachAccountView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth
    
    def get(self, request):
        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)
        gt_obj = HubspotCrmProject.objects.get(user=user)
        gt_obj.delete()
        return Response({"message": "Customer ID detached successfully."}, status=status.HTTP_200_OK)



class GetNewAccessTokenView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth

    def post(self, request):

        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)

        refresh_token = request.data.get("refresh_token")

        """Exchange refresh token for a new access token"""
        token_url = "https://api.hubapi.com/oauth/v1/token"
        
        CLIENT_ID = HUBSPOT_CLIENT_ID
        CLIENT_SECRET = HUBSPOT_CLIENT_SECRET
        REFRESH_TOKEN = refresh_token
        REDIRECT_URI = HUBSPOT_REDIRECT_URI

        data = {
            "grant_type": "refresh_token",
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "refresh_token": REFRESH_TOKEN,
            "redirect_uri": REDIRECT_URI
        }
        
        encoded_data = urllib.parse.urlencode(data).encode('utf-8')
        
        req = urllib.request.Request(
            token_url,
            data=encoded_data,
            headers={'Content-Type': 'application/x-www-form-urlencoded'},
            method='POST'
        )
        
        try:
            with urllib.request.urlopen(req) as response:
                result = json.loads(response.read().decode('utf-8'))
                return result['access_token']
        except urllib.error.HTTPError as e:
            print(f"Error refreshing token: {e.read().decode()}")
            return None


class GetCredentialsView(APIView):
    permission_classes = [AllowAny]  # Allow any user
    authentication_classes = []      # No built-in auth

    def get(self, request):
        # Get API key from header 'X-API-KEY'
        token = request.headers.get("X-API-KEY")
        if not token:
            return Response({"error": "API key missing"}, status=status.HTTP_401_UNAUTHORIZED)

        try:
            zp_obj = ZipelineApiKey.objects.get(api_key=token)
            # Check if API key has access to HubSpot CRM integration
            if not zp_obj.has_integration_access('hubspot'):
                return Response(
                    {"error": "API key does not have access to HubSpot CRM integration"},
                    status=status.HTTP_403_FORBIDDEN
                )
            gt_obj = HubspotCrmProject.objects.get(user=zp_obj.user)
        except ZipelineApiKey.DoesNotExist:
            return Response({"error": "Invalid API key"}, status=status.HTTP_401_UNAUTHORIZED)
        except HubspotCrmProject.DoesNotExist:
            return Response({"error": "Hubspot CRM project not found for user"}, status=status.HTTP_404_NOT_FOUND)

        data = {
            "refresh_token": gt_obj.refresh_token,
            "hubspot_name": gt_obj.hubspot_name,
        }

        return Response(data, status=status.HTTP_200_OK)
