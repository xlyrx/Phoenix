from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.tenants.models import Tenant
from .models import Subscription


@receiver(post_save, sender=Tenant)
def create_tenant_trial(sender, instance, created, **kwargs):
    if created:
        Subscription.objects.get_or_create(tenant=instance)
