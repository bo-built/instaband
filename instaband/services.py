import csv
import random
import datetime
import networkx as nx
from collections import Counter, defaultdict
from datetime import timedelta
from django.db import transaction
from django.db.models import Q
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
def sync_request_assignments(*, show):
    for song in show.songs.all():
        for part in song.parts.all():
            part.requests.all().update(assigned=False)
            if part.participant:
                part.requests.filter(
                    participant=part.participant).update(assigned=True)
            else:
                part.is_locked = False
                part.save()


@transaction.atomic
def clear_unlocked_assignments(*, show):
    sync_request_assignments(show=show)
    for song in show.songs.all():
        song.parts.filter(is_locked=False).all().update(participant=None)


@transaction.atomic
def assign_requests_optimal(*, show, clear_existing=True):
    """
    Globally optimized part assignment using minimum-cost maximum-flow.

    - Preserves locked and retained assignments.
    - Enforces at most one part per song per participant.
    - Maximizes the number of assigned parts.
    - Minimizes the number of participants with zero assignments.
    - Encourages an even distribution across all participants,
      including existing assignments.
    - Prioritizes top-three requests without compromising fairness.
    """
    if clear_existing:
        clear_unlocked_assignments(show=show)

    # 1. Load all retained assignments
    existing_assignments = list(
        SongPart.objects.filter(
            song__show=show,
            participant__isnull=False,
        ).values_list('participant_id', 'song_id')
    )

    existing_counts = Counter(
        participant_id
        for participant_id, song_id in existing_assignments
    )

    assigned_member_songs = set(existing_assignments)

    # 2. Load eligible requests for unlocked, unassigned parts
    open_requests = [
        request
        for request in PartRequest.objects.filter(
            show=show,
            assigned=False,
            part__is_locked=False,
            part__participant__isnull=True,
        ).select_related('part', 'participant')
        if (request.participant_id, request.song_id)
        not in assigned_member_songs
    ]

    if not open_requests:
        return []

    # 3. Group requests by participant
    requests_by_member = defaultdict(list)

    for request in open_requests:
        requests_by_member[request.participant_id].append(request)

    num_parts = len({request.part_id for request in open_requests})

    # Establish weights so that:
    # participant inclusion > fairness > top-three preferences
    FAIRNESS_WEIGHT = num_parts + 1

    max_possible_count = (
        max(existing_counts.values(), default=0) + num_parts
    )

    FIRST_PART_BONUS = (
        num_parts
        * (2 * max_possible_count + 1)
        * FAIRNESS_WEIGHT
        + num_parts
        + 1
    )

    # 4. Initialize the flow network
    graph = nx.DiGraph()

    source = 'source'
    sink = 'sink'

    graph.add_nodes_from([source, sink])

    # 5. Create participant assignment slots
    for participant_id, member_requests in requests_by_member.items():

        member_node = ('member', participant_id)

        distinct_songs = {
            request.song_id for request in member_requests
        }

        for slot_idx in range(len(distinct_songs)):

            effective_slot = existing_counts[participant_id] + slot_idx

            slot_node = ('slot', participant_id, slot_idx)

            # Increasing marginal cost encourages even distribution.
            cost = (2 * effective_slot + 1) * FAIRNESS_WEIGHT

            # Strongly prioritize participants with zero assignments.
            if effective_slot == 0:
                cost -= FIRST_PART_BONUS

            graph.add_edge(
                source,
                slot_node,
                capacity=1,
                weight=cost,
            )

            graph.add_edge(
                slot_node,
                member_node,
                capacity=1,
                weight=0,
            )

        # 6. Enforce one assignment per participant per song
        for song_id in distinct_songs:

            member_song_node = (
                'member_song',
                participant_id,
                song_id,
            )

            graph.add_edge(
                member_node,
                member_song_node,
                capacity=1,
                weight=0,
            )

    # 7. Connect participant-song nodes to requested parts
    for request in open_requests:

        member_song_node = (
            'member_song',
            request.participant_id,
            request.song_id,
        )

        part_node = ('part', request.part_id)

        graph.add_edge(
            member_song_node,
            part_node,
            capacity=1,
            weight=0 if request.is_top_three else 1,
        )

        # Each part can only be assigned once
        graph.add_edge(
            part_node,
            sink,
            capacity=1,
            weight=0,
        )

    # 8. Maximize filled parts, then minimize assignment cost
    flow = nx.max_flow_min_cost(
        graph,
        source,
        sink,
    )

    # 9. Extract assignments
    parts_to_update = []
    assigned_requests = []
    assigned_part_ids = set()

    for request in open_requests:

        member_song_node = (
            'member_song',
            request.participant_id,
            request.song_id,
        )

        part_node = ('part', request.part_id)

        if flow.get(member_song_node, {}).get(part_node, 0) != 1:
            continue

        if request.part_id in assigned_part_ids:
            continue

        part = request.part
        part.participant_id = request.participant_id
        request.assigned = True

        assigned_part_ids.add(request.part_id)
        parts_to_update.append(part)
        assigned_requests.append(request)

    # 10. Persist assignments
    if assigned_requests:
        SongPart.objects.bulk_update(
            parts_to_update,
            ['participant'],
        )

        PartRequest.objects.bulk_update(
            assigned_requests,
            ['assigned'],
        )

    return assigned_requests


@transaction.atomic
def draft_assignments(*, show, clear_existing=True):
    assigned_requests = assign_requests_optimal(show=show, clear_existing=clear_existing)
    return assigned_requests


@transaction.atomic
def toggle_initial_show_lock(*, show):
    if not show.initial_assigment_lock:
        show.initial_assigment_lock = True
        show.final_assigment_lock = False
        show.save()
    else:
        show.initial_assigment_lock = False
        show.final_assigment_lock = False
        show.save()
    return show


@transaction.atomic
def toggle_final_show_lock(*, show):
    if not show.final_assigment_lock:
        show.initial_assigment_lock = True
        show.final_assigment_lock = True
        SongPart.objects.filter(song__show=show).all().update(
            initial_assigment_lock=True,
            final_assigment_lock=True
        )
        show.save()
    else:
        # leave initial lock in whatever state it was in
        show.final_assigment_lock = False
        SongPart.objects.filter(song__show=show).all().update(
            final_assigment_lock=False
        )
        show.save()
    return show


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
