import requests
from django.conf import settings
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status

from django.http import JsonResponse
from .models import LinkedinAdsProject

import requests
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated
from accounts.models import ZipelineApiKey


LINKEDIN_CLIENT_ID= settings.LINKEDIN_CLIENT_ID
LINKEDIN_CLIENT_SECRET= settings.LINKEDIN_CLIENT_SECRET
LINKEDIN_REDIRECT_URI= settings.REDIRECT_URI
LINKEDIN_BASE_URL= settings.LINKEDIN_BASE_URL
LINKEDIN_VERSION= settings.LINKEDIN_VERSION


class GetUrlView(APIView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    def get(self, request):
        base_url = "https://www.linkedin.com/oauth/v2/authorization"
        scope = "openid%20r_ads_reporting%20profile%20r_organization_social%20rw_organization_admin%20w_member_social%20r_ads%20w_organization_social%20rw_ads%20r_basicprofile%20r_organization_admin%20r_1st_connections_size%20email"
        params = {
            "response_type": "code",
            "client_id": LINKEDIN_CLIENT_ID,
            "redirect_uri": LINKEDIN_REDIRECT_URI,
            "scope": scope,
            "state": "randomstatestring123"
        }
        url = f"{base_url}?{'&'.join([f'{k}={v}' for k, v in params.items()])}"
        print(url)
        return Response({'authorization_url':url})
    


class GetTokenView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth

    def post(self, request):

        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)

        code = request.data.get("code")
        token_url = "https://www.linkedin.com/oauth/v2/accessToken"
        data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": LINKEDIN_REDIRECT_URI,
            "client_id": LINKEDIN_CLIENT_ID,
            "client_secret": LINKEDIN_CLIENT_SECRET,
        }

        response = requests.post(token_url, data=data)
        token_data = response.json()


        LinkedinAdsProject.objects.create(user=user,
                                           refresh_token=token_data.get("refresh_token", None),
					   access_token = token_data.get("access_token", None))

        return Response({
            "connected": True,
            "user": user.username,
        }, status=status.HTTP_200_OK)




def get_access_token(refresh_token):

    if not refresh_token:
        return Response({"error": "refresh_token is required"}, status=400)

    token_url = LINKEDIN_BASE_URL + "oauth/v2/accessToken"
    data = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "client_id": LINKEDIN_CLIENT_ID,
        "client_secret":LINKEDIN_CLIENT_SECRET,
    }

    response = requests.post(token_url, data=data)
    token_data = response.json()

    if "access_token" not in token_data:
        return Response(token_data, status=400)

    return token_data["access_token"]
        

class GetNewAccessTokenView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth

    def post(self, request):

        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)

        refresh_token = request.data.get("refresh_token")
        access_token = get_access_token(refresh_token)

        return Response({
            "access_token": access_token,
        }, status=status.HTTP_200_OK)


class ListClientsView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth

    def get(self, request):
        try:

            user = request.user
            if not user or not user.is_authenticated:
                return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)

            linkedin_obj = LinkedinAdsProject.objects.get(user=user)

            access_token = get_access_token(linkedin_obj.refresh_token)
            if not access_token:
                return Response({'error': 'Empty access token.'}, status=status.HTTP_401_UNAUTHORIZED)

            url = "https://api.linkedin.com/rest/adAccounts?q=search&search=(type:(values:List(BUSINESS)),status:(values:List(ACTIVE)))"
            headers = {
                "Authorization": f"Bearer {access_token}",
                "LinkedIn-Version": LINKEDIN_VERSION,
                "X-Restli-Protocol-Version": "2.0.0",
            }

            response = requests.get(url, headers=headers)
            data = response.json()

            if response.status_code != 200:
                return Response(data, status=response.status_code)

            # Extract only id and name from each element
            simplified_data = [
                {
                    "id": account["id"],
                    "name": account["name"]
                }
                for account in data.get("elements", [])
            ]

            return Response(simplified_data, status=200)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ConnectAccountView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth

    def post(self, request):

        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)

        customer_id = request.data.get("linkedin_id")
        customer_name = request.data.get("linkedin_name")

        ln_obj = LinkedinAdsProject.objects.get(user=user)
        ln_obj.linkedin_id = customer_id
        ln_obj.linkedin_name = customer_name
        ln_obj.save()  

        return Response({"message": "Customer ID attached successfully."}, status=status.HTTP_200_OK)


class DetachAccountView(APIView):
    permission_classes = [IsAuthenticated]  # Require authentication
    authentication_classes = [JWTAuthentication]  # Use JWT auth
    
    def get(self, request):
        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)
        gt_obj = LinkedinAdsProject.objects.get(user=user)
        gt_obj.delete()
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
            # Check if API key has access to LinkedIn Ads integration
            if not zp_obj.has_integration_access('linkedin'):
                return Response(
                    {"error": "API key does not have access to LinkedIn Ads integration"},
                    status=status.HTTP_403_FORBIDDEN
                )
            gt_obj = LinkedinAdsProject.objects.get(user=zp_obj.user)
        except ZipelineApiKey.DoesNotExist:
            return Response({"error": "Invalid API key"}, status=status.HTTP_401_UNAUTHORIZED)
        except LinkedinAdsProject.DoesNotExist:
            return Response({"error": "LinkedIn Ads project not found for user"}, status=status.HTTP_404_NOT_FOUND)

        data = {
            "refresh_token": gt_obj.refresh_token,
            "access_token": gt_obj.access_token,
            "linkedin_id": gt_obj.linkedin_id,
            "linkedin_name": gt_obj.linkedin_name,
        }

        return Response(data, status=status.HTTP_200_OK)

