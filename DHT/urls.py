from django.urls import path
from .api import Dlist, Dht11CreateView

urlpatterns = [
    path("list/", Dlist.as_view(), name="dht-list"),
    path("post/", Dht11CreateView.as_view(), name="dht-create"),
]