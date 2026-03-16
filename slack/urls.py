from django.urls import path
from .views import (
    GetUrlView, 
    GetTokenView, 
    ListChannelsView, 
    DetachAccountView, 
    GetCredentialsView,
    SendTestMessageView
)

urlpatterns = [
    path("get-url/", GetUrlView.as_view(), name="get-url"),
    path("get-token/", GetTokenView.as_view(), name="get-token"),
    path("list-channels/", ListChannelsView.as_view(), name="list-channels"),
    path("detach-account/", DetachAccountView.as_view(), name="detach-account"),
    path("get-credentials/", GetCredentialsView.as_view(), name="get-credentials"),
    path("send-test-message/", SendTestMessageView.as_view(), name="send-test-message"),
]

