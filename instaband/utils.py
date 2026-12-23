import uuid
from datetime import date
from django.core.exceptions import ValidationError


def is_valid_uuid(value: str) -> bool:
    if not isinstance(value, str):
        return False
    try:
        uuid.UUID(value)
        return True
    except (ValueError, AttributeError):
        return False


def validate_future_date(target_date) -> None:
    if target_date <= date.today():
        raise ValidationError("Date must be in the future.")


def validate_show_time_after_signup_deadline(show_time, signup_deadline):
    if show_time <= signup_deadline:
        raise ValidationError("Second date must be before first date.")


def fetch_upcoming_shows_for_user(instaband, user):
    today = date.today()
    member = instaband.members.filter(user=user).first()
    if member.is_admin:
        shows = instaband.shows.filter(signup_deadline__gte=today).all()
    else:
        shows = instaband.shows.filter(
            signup_deadline__gte=today,
            published=True
        ).all()
    return shows
