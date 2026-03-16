from facebook_ads.models import FacebookAdsProject
from google_ads.models import GoogleAdsProject
from google_analytics.models import GoogleAnalyticsProject
from google_search_console.models import GoogleSearchConsoleProject
from hubspot_crm.models import HubspotCrmProject
from linkedin_ads.models import LinkedinAdsProject
from slack.models import SlackIntegration
from .models import ZipelineApiKey

from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated

from django.http import JsonResponse


class IntegrationsStatusView(APIView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    def get(self, request):

        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Valid access token required."}, status=status.HTTP_401_UNAUTHORIZED)


        data = {}
        gt_obj = GoogleAdsProject.objects.filter(user=user).last()
        if gt_obj and gt_obj.customer_name:
            data["google_ads"] = {
                "status": "connected",
                "name": gt_obj.customer_name
            }
        else:
            data["google_ads"] = {
                "status": "not connected",
                "name": ""
            }

        ga_obj = GoogleAnalyticsProject.objects.filter(user=user).last()
        if ga_obj and ga_obj.customer_name:
            data["google_analytics"] = {
                "status": "connected",
                "name": ga_obj.customer_name
            }
        else:
            data["google_analytics"] = {
                "status": "not connected",
                "name": ""
            }

        ga_obj = GoogleSearchConsoleProject.objects.filter(user=user).last()
        if ga_obj and ga_obj.site_name:
            data["google_search_console"] = {
                "status": "connected",
                "name": ga_obj.site_name
            }
        else:
            data["google_search_console"] = {
                "status": "not connected",
                "name": ""
            }

        fb_obj = FacebookAdsProject.objects.filter(user=user).last()
        if fb_obj and fb_obj.customer_name:
            data["facebook"] = {
                "status": "connected",
                "name": fb_obj.customer_name
            }
        else:
            data["facebook"] = {
                "status": "not connected",
                "name": ""
            }

        ln_obj = LinkedinAdsProject.objects.filter(user=user).last()
        if ln_obj and ln_obj.linkedin_name:
            data["linkedin"] = {
                "status": "connected",
                "name": ln_obj.linkedin_name
            }
        else:
            data["linkedin"] = {
                "status": "not connected",
                "name": ""
            }

        hubspot_obj = HubspotCrmProject.objects.filter(user=user).last()
        if hubspot_obj and hubspot_obj.hubspot_name:
            data["hubspot"] = {
                "status": "connected",
                "name": hubspot_obj.hubspot_name
            }
        else:
            data["hubspot"] = {
                "status": "not connected",
                "name": ""
            }


        zipeline_obj = ZipelineApiKey.objects.filter(user=user).last()
        if zipeline_obj and zipeline_obj.api_key:
            data["zipeline"] = {
                "status": "connected",
                "name": zipeline_obj.api_key
            }
        else:
            data["zipeline"] = {
                "status": "not connected",
                "name": ""
            }

        slack_obj = SlackIntegration.objects.filter(user=user).last()
        if slack_obj and slack_obj.workspace_name:
            data["slack"] = {
                "status": "connected",
                "name": slack_obj.workspace_name
            }
        else:
            data["slack"] = {
                "status": "not connected",
                "name": ""
            }

        return JsonResponse(data, safe=False)
