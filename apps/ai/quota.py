from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException

from .models import AICreditBalance, AIUsageEvent


class AIQuotaExceeded(APIException):
    status_code = 402
    default_detail = "The AI credit limit for this billing cycle has been reached."
    default_code = "ai_quota_exceeded"


def _reset_if_new_month(balance):
    now = timezone.now()
    cycle = balance.cycle_started_at
    if (cycle.year, cycle.month) != (now.year, now.month):
        balance.used_credits = 0
        balance.cycle_started_at = now


@transaction.atomic
def reserve_credit(*, tenant, user, product, operation):
    balance, _ = AICreditBalance.objects.get_or_create(tenant=tenant)
    balance = AICreditBalance.objects.select_for_update().get(pk=balance.pk)
    _reset_if_new_month(balance)

    if balance.used_credits >= balance.monthly_limit:
        raise AIQuotaExceeded()

    balance.used_credits += 1
    balance.save(
        update_fields=("used_credits", "cycle_started_at", "updated_at")
    )
    event = AIUsageEvent.objects.create(
        tenant=tenant,
        user=user,
        product=product,
        operation=operation,
    )
    return event


@transaction.atomic
def refund_credit(*, event, error_message):
    event = AIUsageEvent.objects.select_for_update().get(pk=event.pk)
    if event.status != AIUsageEvent.Status.PENDING:
        return

    balance = AICreditBalance.objects.select_for_update().get(
        tenant=event.tenant
    )
    balance.used_credits = max(balance.used_credits - event.credits, 0)
    balance.save(update_fields=("used_credits", "updated_at"))

    event.status = AIUsageEvent.Status.FAILED
    event.error_message = error_message[:2000]
    event.save(update_fields=("status", "error_message"))


def complete_event(*, event, model, input_tokens=0, output_tokens=0):
    event.status = AIUsageEvent.Status.SUCCEEDED
    event.model = model
    event.input_tokens = input_tokens or 0
    event.output_tokens = output_tokens or 0
    event.save(
        update_fields=(
            "status",
            "model",
            "input_tokens",
            "output_tokens",
        )
    )


def get_balance(tenant):
    balance, _ = AICreditBalance.objects.get_or_create(tenant=tenant)
    _reset_if_new_month(balance)
    balance.save(update_fields=("used_credits", "cycle_started_at", "updated_at"))
    return balance
