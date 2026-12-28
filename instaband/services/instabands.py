import datetime
from django.db import transaction
from django.db.models import Q
from typing import TYPE_CHECKING

from instaband.models import (
    Instaband,
    InstabandMember,
    InstabandInvitationKey,
)

from instaband import utils

if TYPE_CHECKING:
    from django.contrib.auth.models import User


@transaction.atomic
def create_instaband(*, user: "User", instaband_name: str) -> tuple[Instaband, InstabandMember]:
    new_instaband = Instaband.objects.create(name=instaband_name)
    membership = InstabandMember.objects.create(
        instaband=new_instaband,
        user=user,
        is_admin=True
    )

    return new_instaband, membership


def create_instaband_invitation_key(
    *,
    invited_user_email,
    instaband,
) -> InstabandInvitationKey:

    key = InstabandInvitationKey.objects.create(
        instaband=instaband,
        user_email=invited_user_email,
    )
    return key


def create_instaband_member(*, user, instaband, is_admin=False) -> InstabandMember:
    instaband_member = InstabandMember.objects.create(
        user=user,
        instaband=instaband,
        is_admin=is_admin
    )
    return instaband_member


def fetch_instaband_invitation(*, user, token) -> InstabandInvitationKey:
    if not utils.is_valid_uuid(token):
        raise InstabandInvitationKey.DoesNotExist(
            "Provided token is not valid."
        )

    now = datetime.date.today()
    invitation_qs = InstabandInvitationKey.objects.filter(
        Q(expires_at__gte=now) | Q(expires_at__isnull=True),
        user_email__iexact=user.email,
        token=token,
    )

    invitation = invitation_qs.select_for_update()
    if not invitation:
        raise InstabandInvitationKey.DoesNotExist(
            "InstabandInvitationKey matching query does not exist."
        )
    return invitation.get()


@transaction.atomic
def accept_instaband_invitation(*, user, token) -> InstabandMember:
    invitation = fetch_instaband_invitation(user=user, token=token)
    instaband_member = create_instaband_member(
        user=user,
        instaband=invitation.instaband
    )
    invitation.delete()
    return instaband_member


@transaction.atomic
def accept_instaband_invitation_with_valid_token(*, user, invitation) -> InstabandMember:
    instaband_member = create_instaband_member(
        user=user,
        instaband=invitation.instaband
    )
    invitation.delete()
    return instaband_member


def add_user_to_instaband(*, user, instaband) -> InstabandMember:
    instaband_member, created = InstabandMember.objects.get_or_create(
        user=user,
        instaband=instaband
    )
    return instaband_member
