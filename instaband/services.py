import uuid
from datetime import timedelta
from django.utils import timezone
from django.db import transaction

from instaband.models import (
    Instaband,
    InstabandUser,
    InstabandInvitationKey,
)


def is_valid_uuid(value: str) -> bool:
    if not isinstance(value, str):
        return False
    try:
        uuid.UUID(value)
        return True
    except (ValueError, AttributeError):
        return False


@transaction.atomic
def create_instaband(*, user, instaband_name) -> Instaband:
    new_instaband = Instaband.objects.create(name=instaband_name)
    InstabandUser.objects.create(
        instaband=new_instaband,
        user=user,
        is_admin=True
    )

    return new_instaband


@transaction.atomic
def create_instaband_invitation_key(
    *,
    invited_user_email,
    instaband,
    expires_at_days=7,
    expires_never=False
) -> InstabandInvitationKey:
    if expires_never:
        expires_at = None
    else:
        expires_at = timezone.now() + timedelta(days=expires_at_days)

    key = InstabandInvitationKey.objects.create(
        instaband=instaband,
        user_email=invited_user_email,
        expires_at=expires_at
    )
    return key


def fetch_instaband_invitation(*, user, token) -> InstabandInvitationKey:
    if not is_valid_uuid(token):
        raise InstabandInvitationKey.DoesNotExist(
            "InstabandInvitationKey matching query does not exist."
        )

    now = timezone.now()
    return InstabandInvitationKey.objects.get(
        user_email=user.email,
        token=token,
        expires_at__gte=now
    )


@transaction.atomic
def accept_instaband_invitation(*, user, token) -> InstabandUser:
    invitation = fetch_instaband_invitation(user=user, token=token)
    instaband_user = InstabandUser.objects.create(
        user=user,
        instaband=invitation.instaband,
    )
    invitation.delete()
    return instaband_user
