import uuid
from datetime import date
from django.core.exceptions import ValidationError

from instaband.models import Show


def is_valid_uuid(value: str) -> bool:
    if not isinstance(value, str):
        return False
    try:
        uuid.UUID(value)
        return True
    except (ValueError, AttributeError):
        return False


def validate_future_date(target_date: date) -> None:
    if target_date <= date.today():
        raise ValidationError("Date must be in the future.")


def validate_show_time_after_signup_deadline(show_date: date, signup_deadline: date) -> None:
    if show_date <= signup_deadline:
        raise ValidationError("Second date must be before first date.")


def fetch_upcoming_shows_for_user(instaband, user):
    member = instaband.members.filter(user=user).first()
    if member.is_admin:
        shows = instaband.shows.filter(
            state__lt=Show.State.OVER,
        ).all()
    else:
        shows = instaband.shows.filter(
            state__gte=Show.State.PUBLISHED,
            state__lt=Show.State.OVER,
        ).all()
    return shows
