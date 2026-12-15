from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("led/<str:state>/", views.toggle_led, name="toggle_led"),
    path("latest/", views.latest_json, name="latest_json"),
    path("incident/status/", views.incident_status, name="incident_status"),
    path("incident/update/", views.incident_update, name="incident_update"),
    path("incident/archive/", views.incident_archive, name="incident_archive"),
    path("incident/<int:pk>/", views.incident_detail, name="incident_detail"),
]