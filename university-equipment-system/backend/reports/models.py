from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=80, db_index=True)
    target_model = models.CharField(max_length=80, db_index=True)
    target_id = models.CharField(max_length=64, db_index=True)
    target_label = models.CharField(max_length=255)
    previous_value = models.JSONField(null=True, blank=True)
    new_value = models.JSONField(null=True, blank=True)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["target_model", "target_id"]),
            models.Index(fields=["action", "-created_at"]),
        ]

    def __str__(self) -> str:
        actor_name = self.actor.username if self.actor else "system"
        return f"{self.created_at:%Y-%m-%d %H:%M} | {actor_name} | {self.action} | {self.target_label}"


class SystemSetting(models.Model):
    institution_name = models.CharField(
        max_length=200,
        default="University Laboratory & Equipment Office",
    )
    default_max_borrow_days = models.PositiveIntegerField(default=7)
    return_reminder_hours_before = models.PositiveIntegerField(default=24)
    allow_borrower_qr_scan = models.BooleanField(default=True)
    require_approval_for_reservations = models.BooleanField(default=True)
    support_email = models.EmailField(default="equipment-office@university.edu")
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_settings",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "System Setting"
        verbose_name_plural = "System Settings"

    @classmethod
    def get_solo(cls) -> "SystemSetting":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self) -> str:
        return self.institution_name
