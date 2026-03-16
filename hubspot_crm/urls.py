from django.urls import path
from .views import GetUrlView, GetTokenView, DetachAccountView, GetNewAccessTokenView, GetCredentialsView

urlpatterns = [
    path("get-url/", GetUrlView.as_view(), name="get-url"),
    path("get-token/", GetTokenView.as_view(), name="get-token"),
    path("detach-account/", DetachAccountView.as_view(), name="detach-account"),    
    path("get-new-access-token/", GetNewAccessTokenView.as_view(), name="get-new-access-token"),
    path("get-credentials/", GetCredentialsView.as_view(), name="get-credentials"),
]
