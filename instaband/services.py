import csv
import random
import datetime
from django.db.models import Q
from datetime import timedelta
from django.db import transaction
from django.contrib.auth.models import User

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
def create_instaband(*, user, instaband_name) -> tuple:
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
    expires_at_days=7,
    expires_never=False
) -> InstabandInvitationKey:
    if expires_never:
        expires_at = None
    else:
        expires_at = datetime.date.today() + timedelta(days=expires_at_days)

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


def create_instaband_show(
        *,
        instaband,
        show_name,
        signup_deadline=None,
        show_date=None,
        show_time=None,
        description=None
) -> Show:

    new_show = Show.objects.create(
        name=show_name,
        instaband=instaband,
        signup_deadline=signup_deadline,
        show_date=show_date,
        show_time=show_time,
        description=description,
    )
    return new_show


@transaction.atomic
def add_song_to_show(
    *,
    show,
    artist,
    title,
    generate_generic_parts=True,
    reference_link=None
) -> Song:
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

    if generate_generic_parts:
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
def add_member_request_to_song(*, song, song_part, participant) -> PartRequest:

    request_exists = PartRequest.objects.filter(
        participant=participant,
        part=song_part,
    ).first()

    if request_exists:
        request_exists.delete()
        return None

    PartRequest.objects.filter(
        participant=participant,
        song=song
    ).all().delete()

    request, created = song.requests.get_or_create(
        show=song.show,
        part=song_part,
        participant=participant
    )
    return request


def get_top_three_for_participant(*, show, participant) -> list:
    return PartRequest.objects.filter(
        song__show=show,
        participant=participant,
        is_top_three=True,
    ).all()


def set_request_to_top_three(*, request) -> PartRequest:
    participant = request.participant
    current_top_three = get_top_three_for_participant(
        show=request.song.show,
        participant=participant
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
def clear_all_assignments(*, show):
    for song in show.songs.all():
        song.parts.all().update(participant=None)


@transaction.atomic
def assign_top_three_roles(*, show):
    """
    RULES:
    1) Attempt to give each user who signed up should get at least 1 role
    2) Attempt to give each user who set top three 1 of those roles
    3) Otherwise fill roles randomly and evenly
    """
    assigned_participants = []
    assigned_parts = []

    # 1) Try to give everyone their top three roles

    for i in range(0, 2):
        for particpant in show.participating_members:
            random_top_three = particpant.requests.filter(
                show=show,
                is_top_three=True,
            ).exclude(part__in=assigned_parts).order_by('?').first()
            if random_top_three:
                random_top_three.part.participant = particpant
                assigned_parts.append(random_top_three.part)
                random_top_three.part.save()
                assigned_participants.append(particpant)
    return assigned_parts


@transaction.atomic
def draft_assignments(*, show):
    """
    RULES:
    1) Attempt to give each user who signed up should get at least 1 role
    2) Attempt to give each user who set top three 1 of those roles
    3) Otherwise fill roles randomly and evenly
    """
    draft_assignments = []
    assigned_participants = []
    for song in show.songs.all().order_by('?'):
        # print(f"assigning parts for '{song.title}'")
        for part in song.parts.all():
            request = None
            # print(f"assigning '{part.name}'")
            # 1. Check for people who do not have a part yet and put this role
            # in their top three
            unassigned_top_three_requests = part.requests.filter(
                is_top_three=True
            ).exclude(participant__in=assigned_participants).all()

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
                    unassigned_requests = part.requests.exclude(
                        participant__in=assigned_participants).all()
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
                assignee = request.participant
                assigned_participants.append(assignee)
                part.participant = assignee
                part.save()
                draft_assignments.append(part)

    return draft_assignments


def add_user_to_instaband(*, user, instaband) -> InstabandMember:
    instaband_member, created = InstabandMember.objects.get_or_create(
        user=user,
        instaband=instaband
    )
    return instaband_member


@transaction.atomic
def preload_demo_users_into_instaband(*, instaband) -> list:
    users = []
    with open(
        "data/Demo Account Data - Users.csv",
        mode="r",
        newline="",
        encoding="utf-8"
    ) as file:
        reader = csv.DictReader(file)
        lines = list(reader)
        for line in lines:
            user, created = User.objects.get_or_create(
                username=line['email']
            )
            user.email = line['email']
            user.first_name = line['first_name']
            user.last_name = line['last_name']
            user.save()

            instaband_member = add_user_to_instaband(
                user=user,
                instaband=instaband
            )
            users.append(instaband_member)

    return users


@transaction.atomic
def preload_shows_into_instaband(*, instaband) -> list:
    shows = []
    today = datetime.date.today()
    signup_diff = -3
    show_diff = 20
    show_time = '15:00:00'
    with open(
        "data/Demo Account Data - Songs.csv",
        mode="r",
        newline="",
        encoding="utf-8"
    ) as file:
        reader = csv.DictReader(file)
        lines = list(reader)
        current_show = None
        current_signup_diff = signup_diff
        current_show_diff = show_diff
        for line in lines:
            line_show = line.get('Show').strip()
            if line_show and current_show != line_show:
                current_show = line_show

                signup_deadline = today + timedelta(days=current_signup_diff)
                show_date = today + timedelta(days=current_show_diff)

                show = instaband.shows.filter(name__iexact=current_show).first()
                if show:
                    show.signup_deadline = signup_deadline
                    show.show_date = show_date
                    show.show_time = show_time
                    show.description = line['Description']
                    show.save()

                    show.songs.all().delete()
                else:
                    show = create_instaband_show(
                        instaband=instaband,
                        show_name=current_show,
                        signup_deadline=signup_deadline,
                        show_date=show_date,
                        show_time=show_time,
                        description=line['Description'],
                    )
                current_signup_diff += 20
                current_show_diff += 20

                shows.append(show)

            song = add_song_to_show(
                show=show,
                artist=line['Artist'],
                title=line['Title'],
                generate_generic_parts=False,
                reference_link=line['Reference Link'],
            )

            parts = [
                "Vocals - Lead",
                "Vocals - Backup",
                "Lead Guitar",
                "Rhythm Guitar",
                "Bass",
                "Drums",
                "Keys",
                "Strings (Other)",
            ]

            for part in parts:
                if line.get(part) == 'x':
                    # print(f"adding {part} to '{song.title}'")
                    add_part_to_song(
                        song=song, part_name=part
                    )
    return shows


@transaction.atomic
def generate_demo_song_selections(*, show):
    i = 0
    for ibu in show.instaband.members.all():
        songs = random.sample(list(show.songs.all()), 6)
        for song in songs:
            part = random.choice(song.parts.all())
            request = add_member_request_to_song(
                song=song,
                song_part=part,
                participant=ibu
            )
            current_top_three = get_top_three_for_participant(
                show=song.show,
                participant=ibu
            )
            if i % 3 == 0 and current_top_three.count() < 3:
                set_request_to_top_three(request=request)
            i += 1


@transaction.atomic
def preload_demo_data(*, user, instaband=None) -> tuple:
    if not instaband:
        instaband, membership = create_instaband(user=user, instaband_name='Demo Band')

    users = preload_demo_users_into_instaband(instaband=instaband)
    shows = preload_shows_into_instaband(instaband=instaband)
    for show in shows:
        show.published = True
        show.save()
        generate_demo_song_selections(show=show)
    return (users, shows)
