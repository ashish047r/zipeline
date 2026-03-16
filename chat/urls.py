from django.urls import path
from .views import MessageView, ListThreadsView, CreateThreadView, UpdateThreadView, CustomPromptView, CustomPromptDetailView, CompanyContextView

urlpatterns = [
    path('sessions/<uuid:session_id>/messages/', MessageView.as_view(), name='message-view'),
    path('sessions/<uuid:session_id>/update/', UpdateThreadView.as_view(), name='update-thread-view'),
    path('sessions/list/', ListThreadsView.as_view(), name='list-threads-view'),
    path('sessions/create/', CreateThreadView.as_view(), name='create-thread-view'),
    path('prompts/', CustomPromptView.as_view(), name='custom-prompt-view'),
    path('prompts/<int:pk>/', CustomPromptDetailView.as_view(), name='custom-prompt-detail-view'),
    path('company-context/', CompanyContextView.as_view(), name='company-context-view'),
]