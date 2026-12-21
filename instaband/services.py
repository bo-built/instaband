import random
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
from instaband import exceptions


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
            "Provided token is not valid."
        )

    now = timezone.localdate()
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


def create_instaband_show(
        *,
        instaband,
        show_name,
        signup_deadline,
        show_time,
) -> Show:
    utils.validate_future_date(signup_deadline)
    utils.validate_future_date(show_time)
    utils.validate_show_time_after_signup_deadline(show_time, signup_deadline)

    new_show = Show.objects.create(
        name=show_name,
        instaband=instaband,
        signup_deadline=signup_deadline,
        show_time=show_time,
    )
    return new_show


@transaction.atomic
def add_song_to_show(*, show, artist, title, reference_link=None) -> Song:
    DEFAULT_PARTS = [
        'Vocals - lead',
        'Vocals - backup',
        'Drums',
        'Bass',
        'Keys',
        'Electric Guitar - lead',
        'Acoustic Guitar - rhythm',
    ]
    song = Song.objects.create(
        show=show,
        artist=artist,
        title=title,
        reference_link=reference_link
    )

    for part in DEFAULT_PARTS:
        add_part_to_song(
            song=song,
            part_name=part
        )
    return song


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


@transaction.atomic
def add_member_request_to_song(*, song, song_part, member) -> PartRequest:
    PartRequest.objects.filter(
        member=member,
        song=song
    ).all().delete()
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
        raise exceptions.LimitExceeded(
            '"Top Three" is already set - remove a song from top three to add another'
        )
    else:
        request.is_top_three = True
        request.save()
    return request


def remove_item_from_top_three(*, request) -> PartRequest:
    request.is_top_three = False
    request.save()
    return request


@transaction.atomic
def draft_assignments(*, show):
    """
    RULES:
    1) Attempt to give each user who signed up should get at least 1 role
    2) Attempt to give each user who set top three 1 of those roles
    3) Otherwise fill roles randomly and evenly
    """
    draft_assignments = []
    assigned_members = []
    for song in show.songs.all():
        # print(f"assigning parts for '{song.title}'")
        for part in song.parts.all():
            request = None
            # print(f"assigning '{part.name}'")
            # 1. Check for people who do not have a part yet and put this role
            # in their top three
            unassigned_top_three_requests = part.requests.filter(
                is_top_three=True
            ).exclude(member__in=assigned_members).all()

            if unassigned_top_three_requests:
                request = random.choice(unassigned_top_three_requests)
                # print(f"found an unassinged top 3:  '{request.member.user.first_name}'")
            else:
                # 2. Check for people who put this in their top three in general
                general_top_three_requests = part.requests.filter(
                    is_top_three=True
                )
                if general_top_three_requests:
                    request = random.choice(general_top_three_requests)
                    # print(f"found a general top 3:  '{request.member.user.first_name}'")
                else:
                    # 3. Check for people who signed up below top three and are not assigned yet
                    unassigned_requests = part.requests.exclude(member__in=assigned_members).all()
                    if unassigned_requests:
                        request = random.choice(unassigned_requests)
                        # print(f"found an unassigned request:  '{request.member.user.first_name}'")
                    else:
                        # 4. Check for people who signed up and are already assigned
                        requests = part.requests.all()
                        if requests:
                            request = random.choice(requests)
                            # print(f"found an request:  '{request.member.user.first_name}'")

            if request:
                assignee = request.member
                assigned_members.append(assignee)
                part.member = assignee
                part.save()
                draft_assignments.append(part)

    return draft_assignments
