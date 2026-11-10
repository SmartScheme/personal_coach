from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.db.models import SubscriptionTier, User


def grant_pro(user: User, days: int = 0) -> None:
    """PRO muddatini uzaytiradi: amaldagi obuna tugamagan bo'lsa, uning ustiga qo'shiladi."""
    days = days or settings.PRO_DAYS
    now = datetime.now(timezone.utc)
    base = user.pro_expires_at if user.pro_expires_at and user.pro_expires_at > now else now
    user.pro_expires_at = base + timedelta(days=days)
    user.is_pro = True
    user.subscription_tier = SubscriptionTier.PRO


def revoke_pro(user: User, days: int = 0) -> None:
    """To'lov bekor qilinganda (refund) berilgan kunlarni qaytarib oladi."""
    days = days or settings.PRO_DAYS
    if not user.pro_expires_at:
        return
    user.pro_expires_at -= timedelta(days=days)
    if user.pro_expires_at <= datetime.now(timezone.utc):
        user.is_pro = False
        user.subscription_tier = SubscriptionTier.FREE


TRIAL_DAYS = 7


def start_trial(user: User) -> bool:
    """1 haftalik bepul PRO (bir marta). Qaytadi: berilgan bo'lsa True."""
    from app.core.deps import pro_active

    if user.trial_used or pro_active(user):
        return False
    grant_pro(user, TRIAL_DAYS)
    user.subscription_tier = SubscriptionTier.TRIAL
    user.trial_used = True
    return True
