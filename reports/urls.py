from django.urls import path
from . import views

urlpatterns = [
    path('', views.ScheduledReportListCreateView.as_view(), name='report-list-create'),
    path('<int:pk>/', views.ScheduledReportDetailView.as_view(), name='report-detail'),
    path('<int:pk>/send-test-email/', views.SendTestEmailView.as_view(), name='send-test-email'),
    path('<int:pk>/send-test-slack/', views.SendTestSlackMessageView.as_view(), name='send-test-slack'),
    path('<int:pk>/logs/', views.ReportExecutionLogView.as_view(), name='report-logs'),
]

