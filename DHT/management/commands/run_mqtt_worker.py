import json
import os
import ssl
from pathlib import Path
import paho.mqtt.client as mqtt
from django.core.management.base import BaseCommand
from DHT.models import TelemetryReading

BASE_DIR = Path(__file__).resolve().parents[3]


def load_env_file(env_name: str):
    env_path = BASE_DIR / f".env.{env_name}"
    if not env_path.exists():
        print(f"Fichier introuvable : {env_path}")
        return
    for raw_line in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ[key] = value


TOPIC_TELEMETRY = "sensors/esp8266-001/dht11"
TOPIC_LED = "devices/esp8266-001/cmd/led"


class Command(BaseCommand):
    help = "Ecoute le broker MQTT et enregistre les mesures DHT11 dans Django"

    def add_arguments(self, parser):
        parser.add_argument(
            "--env",
            default="local",
            choices=["local", "online"],
            help="Choisit .env.local (par defaut) ou .env.online",
        )

    def handle(self, *args, **options):
        env_choice = options["env"]
        load_env_file(env_choice)

        broker = os.getenv("MQTT_BROKER", "127.0.0.1").strip()
        port = int(os.getenv("MQTT_PORT", "1883").strip())
        user = os.getenv("MQTT_USER", "").strip()
        password = os.getenv("MQTT_PASSWORD", "").strip()
        use_tls = os.getenv("MQTT_TLS", "").strip().lower() in ("1", "true", "yes") or port == 8883

        self.stdout.write(f"Mode environnement : {env_choice} (.env.{env_choice})")

        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

        if user:
            client.username_pw_set(user, password)

        if use_tls:
            client.tls_set(cert_reqs=ssl.CERT_REQUIRED)

        def on_connect(client, userdata, flags, reason_code, properties):
            if reason_code == 0:
                self.stdout.write(
                    self.style.SUCCESS(f"Connecte au broker MQTT ({broker}:{port})")
                )
                client.subscribe(TOPIC_TELEMETRY)
                self.stdout.write(f"Abonne au topic : {TOPIC_TELEMETRY}")
            else:
                self.stdout.write(
                    self.style.ERROR(f"Echec connexion MQTT, code={reason_code}")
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
                self.stdout.write(f"Mesure enregistree : {temp} C / {hum} %")
            except Exception as exc:
                self.stdout.write(self.style.ERROR(f"Erreur trame MQTT : {exc}"))

        client.on_connect = on_connect
        client.on_message = on_message
        self.stdout.write(
    f"Debug MQTT -> broker={broker!r}, port={port!r}, user={user!r}, use_tls={use_tls!r}"
)
        client.connect(broker, port, keepalive=60)
        client.loop_forever()
