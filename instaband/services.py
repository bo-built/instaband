from django.db.models import Q
from datetime import timedelta
from django.utils import timezone
from django.db import transaction

from instaband.models import (
    Instaband,
    InstabandMember,
    InstabandInvitationKey,
    Show,
    Song,
    SongPart,
    PartRequest,
)

from instaband import utils


@transaction.atomic
def create_instaband(*, user, instaband_name) -> Instaband:
    new_instaband = Instaband.objects.create(name=instaband_name)
    InstabandMember.objects.create(
        instaband=new_instaband,
        user=user,
        is_admin=True
    )

    return new_instaband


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
        expires_at = timezone.localdate() + timedelta(days=expires_at_days)

    key = InstabandInvitationKey.objects.create(
        instaband=instaband,
        user_email=invited_user_email,
        expires_at=expires_at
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
            "InstabandInvitationKey matching query does not exist."
        )

    now = timezone.localdate()
    invitation_qs = InstabandInvitationKey.objects.filter(
        Q(expires_at__gte=now) | Q(expires_at__isnull=True),
        user_email=user.email,
        token=token,
    )

    invitation = invitation_qs.select_for_update()
    if not invitation:
        raise InstabandInvitationKey.DoesNotExist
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


def create_instaband_show(*, instaband, show_name, signup_expiration=None) -> Show:
    if signup_expiration:
        utils.validate_future_date(signup_expiration)

    new_show = Show.objects.create(
        name=show_name,
        instaband=instaband,
        signup_expiration=signup_expiration
    )
    return new_show


def add_song_to_show(*, show, artist, title, reference_link=None) -> Song:
    return Song.objects.create(
        show=show,
        artist=artist,
        title=title,
        reference_link=reference_link
    )


def remove_song_from_show(*, show, song) -> list:
    song.delete()
    return show.songs


def add_part_to_song(*, song, part_name) -> SongPart:
    part, created = song.parts.get_or_create(
        name=part_name
    )
    return part


@transaction.atomic
def add_parts_to_song(*, song, parts) -> list:
    song_parts = []
    for part in parts:
        song_parts.append(add_part_to_song(song=song, part_name=part))
    return song_parts


def add_member_request_to_song(*, song, song_part, member) -> PartRequest:
    request, created = song.requests.get_or_create(
        part=song_part,
        member=member
    )
    return request


def get_top_three_for_member(*, show, member) -> list:
    return PartRequest.objects.filter(
        song__show=show,
        member=member,
        is_top_three=True,
    ).all()


def set_request_to_top_three(*, request) -> PartRequest:
    member = request.member
    current_top_three = get_top_three_for_member(
        show=request.song.show,
        member=member
    )
    if request in current_top_three:
        return request

    if current_top_three.count() == 3:
        raise utils.LimitExceeded(
            '"Top Three" is already set - remove a song from top three to add another'
        )
    else:
        request.is_top_three = True
        request.save()
    return request


def draft_assignments(*, show):
    pass


def remove_item_from_top_three(*, request) -> PartRequest:
    request.is_top_three = False
    request.save()
    return request
