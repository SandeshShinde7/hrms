from django.urls import path
from . import views

urlpatterns = [
    path("start-automation/", views.start_automation, name="chatbot-start-automation"),
    path("automation-status/", views.automation_status, name="chatbot-automation-status"),
]
