import os
from django.conf import settings
from django.core.mail import send_mail
from rest_framework import generics
from .models import Dht11
from .serializers import DHT11serialize
from .utils import send_telegram_alert


class Dlist(generics.ListAPIView):
    queryset = Dht11.objects.all()
    serializer_class = DHT11serialize


class Dht11CreateView(generics.CreateAPIView):
    queryset = Dht11.objects.all()
    serializer_class = DHT11serialize

    def perform_create(self, serializer):
        instance: Dht11 = serializer.save()

        # Adaptez le seuil selon votre scénario Cold Chain
        if instance.temperature is not None and instance.temperature > 25:
            alerte_msg = (
                f"Alerte Cold Chain ! Température : {instance.temperature} °C | "
                f"Humidité : {instance.humidity} %"
            )

            send_telegram_alert(alerte_msg)

            recipient = os.environ.get("ALERT_EMAIL_RECIPIENT") or settings.EMAIL_HOST_USER
            if recipient and settings.EMAIL_HOST_USER and settings.EMAIL_HOST_PASSWORD:
                try:
                    send_mail(
                        subject="Alerte Température Cold Chain (DHT11)",
                        message=alerte_msg,
                        from_email=settings.DEFAULT_FROM_EMAIL or settings.EMAIL_HOST_USER,
                        recipient_list=[recipient],
                        fail_silently=False,
                    )
                except Exception as exc:
                    print(f"Erreur Gmail : {exc}")