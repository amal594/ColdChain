from django.contrib import admin
from .models import Dht11
admin.site.register(Dht11)
from .models import TelemetryReading
from .models import TelemetryReading, Incident

@admin.register(TelemetryReading)
class TelemetryReadingAdmin(admin.ModelAdmin):
    list_display = ("device_id", "temperature", "humidity", "created_at")
    list_filter = ("device_id",)

admin.site.register(Incident)