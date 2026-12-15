import json
import os
import paho.mqtt.client as mqtt
from django.core.management.base import BaseCommand
from django.utils import timezone
from DHT.models import TelemetryReading, Incident

MQTT_BROKER = os.getenv("MQTT_BROKER", "127.0.0.1")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
TOPIC_TELEMETRY = "sensors/esp8266-001/dht11"
TOPIC_LED = "devices/esp8266-001/cmd/led"
TEMP_ALERT_THRESHOLD = 25.0


class Command(BaseCommand):
    help = "Écoute Mosquitto et enregistre les mesures DHT11 dans Django"

    def handle(self, *args, **options):
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

        def on_connect(client, userdata, flags, reason_code, properties):
            if reason_code == 0:
                self.stdout.write(
                    self.style.SUCCESS(f"Connecté à Mosquitto ({MQTT_BROKER}:{MQTT_PORT})")
                )
                client.subscribe(TOPIC_TELEMETRY)
                self.stdout.write(f"Abonné au topic : {TOPIC_TELEMETRY}")
            else:
                self.stdout.write(
                    self.style.ERROR(f"Échec connexion MQTT, code={reason_code}")
                )

        def on_message(client, userdata, msg):
            try:
                data = json.loads(msg.payload.decode("utf-8").strip())
                temp = float(data["temperature"])
                hum = float(data["humidity"])

                TelemetryReading.objects.create(
                    device_id="esp8266-001",
                    temperature=temp,
                    humidity=hum,
                )

                # --- Gestion automatique des incidents (plage normale : 2°C à 8°C) ---
                is_incident = (temp < 2.0 or temp > 8.0)
                incident = Incident.objects.filter(is_open=True).order_by("-start_at").first()

                if is_incident:
                    if incident is None:
                        incident = Incident.objects.create(is_open=True, counter=0, max_temp=temp)
                    incident.counter += 1
                    if temp > incident.max_temp:
                        incident.max_temp = temp
                    incident.save()
                else:
                    if incident is not None:
                        incident.is_open = False
                        incident.end_at = timezone.now()
                        incident.save()

                self.stdout.write(f"Enregistré : {temp}°C / {hum}%")

                if temp > TEMP_ALERT_THRESHOLD:
                    client.publish(TOPIC_LED, "ON")
                else:
                    client.publish(TOPIC_LED, "OFF")

            except Exception as exc:
                self.stdout.write(self.style.WARNING(f"Message ignoré : {exc}"))

        client.on_connect = on_connect
        client.on_message = on_message

        client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
        client.loop_forever()