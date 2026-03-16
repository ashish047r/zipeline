"""
URL configuration for zipeline_mcp project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from django.urls import include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/accounts/', include('accounts.urls')),
    path('api/google-ads/', include('google_ads.urls')),
    path('api/google-analytics/', include('google_analytics.urls')),
    path('api/google-search-console/', include('google_search_console.urls')),
    path('api/facebook-ads/', include('facebook_ads.urls')),
    path('api/hubspot-crm/', include('hubspot_crm.urls')),
    path('api/linkedin-ads/', include('linkedin_ads.urls')),
    path('api/chat/', include('chat.urls')),
    path('api/reports/', include('reports.urls')),
    path('api/slack/', include('slack.urls')),
]
