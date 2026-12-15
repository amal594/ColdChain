import json
import os
import paho.mqtt.publish as publish
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import Incident, TelemetryReading

MQTT_BROKER = os.getenv("MQTT_BROKER", "127.0.0.1")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
TOPIC_LED = "devices/esp8266-001/cmd/led"


def _serialize_incident(inc):
    return {
        "id": inc.id,
        "is_open": inc.is_open,
        "counter": inc.counter,
        "max_temp": inc.max_temp,
        "start_at": inc.start_at.isoformat() if inc.start_at else None,
        "op1_ack": inc.op1_ack,
        "op1_comment": inc.op1_comment,
        "op1_saved_at": inc.op1_saved_at.isoformat() if inc.op1_saved_at else None,
        "op2_ack": inc.op2_ack,
        "op2_comment": inc.op2_comment,
        "op2_saved_at": inc.op2_saved_at.isoformat() if inc.op2_saved_at else None,
        "op3_ack": inc.op3_ack,
        "op3_comment": inc.op3_comment,
        "op3_saved_at": inc.op3_saved_at.isoformat() if inc.op3_saved_at else None,
    }


def dashboard(request):
    latest = TelemetryReading.objects.first()
    history = list(TelemetryReading.objects.all()[:20])
    chronological = list(reversed(history))

    return render(request, "DHT/dashboard.html", {
        "latest": latest,
        "history": history[:15],
        "chart_labels": json.dumps([r.created_at.strftime("%H:%M:%S") for r in chronological]),
        "chart_temps": json.dumps([float(r.temperature) for r in chronological]),
        "chart_hums": json.dumps([float(r.humidity) for r in chronological]),
    })


def latest_json(request):
    last = TelemetryReading.objects.first()
    if not last:
        return JsonResponse({"detail": "no data"}, status=404)

    history = list(TelemetryReading.objects.all()[:20])
    chronological = list(reversed(history))

    return JsonResponse({
        "device_id": last.device_id,
        "temperature": float(last.temperature),
        "humidity": float(last.humidity),
        "timestamp": last.created_at.isoformat(),
        "chart_labels": [r.created_at.strftime("%H:%M:%S") for r in chronological],
        "chart_temps": [float(r.temperature) for r in chronological],
        "chart_hums": [float(r.humidity) for r in chronological],
    })


def incident_status(request):
    inc = Incident.objects.filter(is_open=True).order_by("-start_at").first()
    if not inc:
        return JsonResponse({"is_open": False, "counter": 0})
    return JsonResponse(_serialize_incident(inc))


@require_POST
def incident_update(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"error": "invalid json"}, status=400)

    op = int(data.get("op", 1))
    ack = bool(data.get("ack", False))
    comment = str(data.get("comment", "")).strip()

    inc = Incident.objects.filter(is_open=True).order_by("-start_at").first()
    if not inc:
        return JsonResponse({"error": "no open incident"}, status=400)

    now = timezone.now()
    if op == 1:
        inc.op1_ack = ack
        inc.op1_comment = comment
        inc.op1_saved_at = now
    elif op == 2:
        inc.op2_ack = ack
        inc.op2_comment = comment
        inc.op2_saved_at = now
    else:
        inc.op3_ack = ack
        inc.op3_comment = comment
        inc.op3_saved_at = now

    inc.save()
    return JsonResponse(_serialize_incident(inc))


def incident_archive(request):
    incidents = Incident.objects.filter(is_open=False).order_by("-end_at")
    return render(request, "DHT/incident_archive.html", {"incidents": incidents})


def incident_detail(request, pk):
    incident = get_object_or_404(Incident, pk=pk)
    return render(request, "DHT/incident_detail.html", {"incident": incident})


@require_POST
def toggle_led(request, state):
    command = state.upper()
    if command in ("ON", "OFF"):
        publish.single(
            TOPIC_LED,
            payload=command,
            hostname=MQTT_BROKER,
            port=MQTT_PORT,
        )
    return redirect("dashboard")