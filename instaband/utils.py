import uuid
import datetime
from django.core.exceptions import ValidationError
from django.utils import timezone


def is_valid_uuid(value: str) -> bool:
    if not isinstance(value, str):
        return False
    try:
        uuid.UUID(value)
        return True
    except (ValueError, AttributeError):
        return False


def validate_future_date(target_date: datetime.date) -> None:
    if isinstance(target_date, datetime.datetime):
        target_date = target_date.date()

    if target_date <= timezone.localdate():
        raise ValidationError("Date must be in the future.")


def validate_show_time_after_signup_deadline(show_time, signup_deadline):
    if show_time.date() <= signup_deadline.date():
        raise ValidationError("Second date must be before first date.")
