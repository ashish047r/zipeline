import requests
from django.shortcuts import redirect, render
from django.http import JsonResponse
from rest_framework.response import Response
from rest_framework import status
from .models import FacebookAdsProject
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated
from accounts.models import ZipelineApiKey

import json

FB_APP_ID= settings.FB_APP_ID
FB_APP_SECRET= settings.FB_APP_SECRET
FB_REDIRECT_URI= settings.REDIRECT_URI

class GetUrlView(APIView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    def get(self, request):
        fb_login_url = (
            f"https://www.facebook.com/v17.0/dialog/oauth?"
            f"client_id={FB_APP_ID}&redirect_uri={FB_REDIRECT_URI}&scope=ads_management"
        )
        return JsonResponse({"authorization_url": fb_login_url})



class GetTokenView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth

    def post(self, request):

        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)

        code = request.data.get("code")

        token_url = 'https://graph.facebook.com/v17.0/oauth/access_token'
        params = {
            'client_id': FB_APP_ID,
            'redirect_uri': FB_REDIRECT_URI,
            'client_secret': FB_APP_SECRET,
            'code': code
        }
        resp = requests.get(token_url, params=params)
        data = resp.json()

        access_token = data.get('access_token')

        FacebookAdsProject.objects.create(user=user,
                                            access_token=access_token)

        return JsonResponse({"message": "Facebook connection saved successfully"})


class ListClientsView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth

    def get(self, request):

        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)


        facebook_obj = FacebookAdsProject.objects.get(user=user)
        access_token = facebook_obj.access_token


        url = 'https://graph.facebook.com/v23.0/me/adaccounts'
        params = {'access_token': access_token, 'fields': 'id,name'}
        resp = requests.get(url, params=params)

        data = resp.json()

        simplified_data = [
                {
                    "id": account["id"],
                    "name": account["name"]
                }
                for account in data.get("data", [])
            ]


        return JsonResponse(simplified_data, safe=False)


class ConnectAccountView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth

    def post(self, request):

        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)

        customer_id = request.data.get("id")
        customer_name = request.data.get("name")


        fb_obj = FacebookAdsProject.objects.get(user=user)
        fb_obj.customer_id = customer_id
        fb_obj.customer_name = customer_name
        fb_obj.save()

        return JsonResponse({"message": "Facebook ID attached successfully."})


class DetachAccountView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth
    
    def get(self, request):
        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)
        fb_obj = FacebookAdsProject.objects.get(user=user)
        fb_obj.delete()
        return Response({"message": "Customer ID detached successfully."}, status=status.HTTP_200_OK)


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
            # Check if API key has access to Facebook Ads integration
            if not zp_obj.has_integration_access('facebook'):
                return Response(
                    {"error": "API key does not have access to Facebook Ads integration"},
                    status=status.HTTP_403_FORBIDDEN
                )
            fb_obj = FacebookAdsProject.objects.get(user=zp_obj.user)
        except ZipelineApiKey.DoesNotExist:
            return Response({"error": "Invalid API key"}, status=status.HTTP_401_UNAUTHORIZED)
        except FacebookAdsProject.DoesNotExist:
            return Response({"error": "Facebook Ads project not found for user"}, status=status.HTTP_404_NOT_FOUND)

        data = {
            "access_token": fb_obj.access_token,
            "customer_id": fb_obj.customer_id,
            "customer_name": fb_obj.customer_name,
        }

        return Response(data, status=status.HTTP_200_OK)
