from django.db import transaction
from typing import TYPE_CHECKING

from instaband.models import (
    Instaband,
    InstabandMember,
    InstabandInvitationKey,
)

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


def create_instaband_member(
    *,
    user: "User",
    instaband: Instaband,
    is_admin: bool = False
) -> InstabandMember:
    instaband_member = InstabandMember.objects.create(
        user=user,
        instaband=instaband,
        is_admin=is_admin
    )
    return instaband_member


@transaction.atomic
def accept_instaband_invitation(
    *,
    user: "User",
    invitation: InstabandInvitationKey
) -> InstabandMember:
    instaband_member = create_instaband_member(
        user=user,
        instaband=invitation.instaband
    )
    invitation.delete()
    return instaband_member


def add_user_to_instaband(*, user: "User", instaband: Instaband) -> InstabandMember:
    instaband_member, created = InstabandMember.objects.get_or_create(
        user=user,
        instaband=instaband
    )
    return instaband_member
