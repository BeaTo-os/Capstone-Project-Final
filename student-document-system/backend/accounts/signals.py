from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Profile, User


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Every account gets a profile row so student/staff details have a place to live."""
    if created:
        Profile.objects.get_or_create(user=instance)
