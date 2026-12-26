import csv
import random
import datetime
import heapq
import numpy as np
from collections import Counter, defaultdict
from datetime import timedelta
from scipy.optimize import linear_sum_assignment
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
def clear_all_assignments(*, show):
    for song in show.songs.all():
        song.parts.all().update(participant=None)
    show.requests.all().update(assigned=False)


@transaction.atomic
def assign_top_three_requests(*, show):
    """
    RULES:
    Always pick the participant with the fewest assignments (up to 3)
    and try to find an unassigned role in their top three.
    """
    clear_all_assignments(show=show)
    assigned_requests = []
    assigned_part_ids = set()
    parts_to_update = []

    # all requests eligible for top three assignment
    top_three_requests = list(
        PartRequest.objects.filter(
            show=show,
            is_top_three=True,
        ).select_related('part', 'participant')
    )

    # set up a dictionary of random ordered participants who made top three requests
    # where the value of each item is a random ordered list of that participants
    # top three requests
    requests_by_participant_id = defaultdict(list)
    for request in top_three_requests:
        requests_by_participant_id[request.participant_id].append(request)

    for requests_list in requests_by_participant_id.values():
        random.shuffle(requests_list)

    # (current_assigned_count, random_tie_breaker, participant)
    heap = [
        (0, random.random(), participant.id)
        for participant in show.participating_members
        if participant.id in requests_by_participant_id
    ]
    heapq.heapify(heap)

    while heap:
        assigned_count, _, participant_id = heapq.heappop(heap)

        # Drop out if participant already has 3 assignments
        if assigned_count >= 3:
            continue

        # find a request that isn't assigned to someone else already
        participant_requests = requests_by_participant_id[participant_id]
        chosen_request = None
        while participant_requests:
            candidate = participant_requests.pop()
            if candidate.part_id not in assigned_part_ids:
                chosen_request = candidate
                break

        if chosen_request:
            assigned_part_ids.add(chosen_request.part_id)

            chosen_request.part.participant_id = participant_id
            parts_to_update.append(chosen_request.part)

            chosen_request.assigned = True
            assigned_requests.append(chosen_request)

            # Re-queue participant with incremented count
            heapq.heappush(heap, (assigned_count + 1, random.random(), participant_id))

    if assigned_requests:
        SongPart.objects.bulk_update(parts_to_update, ['participant'])
        PartRequest.objects.bulk_update(assigned_requests, ['assigned'])

    return assigned_requests


@transaction.atomic
def assign_requests_optimal(*, show, clear_existing=True):
    """
    Globally optimal part assignment using scipy.optimize.linear_sum_assignment.
    - Guarantees zero avoidable 0-part members (by swapping/re-routing across songs).
    - Minimizes the max-to-min assignment gap across all participants.
    - Prioritizes is_top_three requests whenever it doesn't worsen fairness.
    - Enforces at most 1 part per song per participant.
    """
    if clear_existing:
        clear_all_assignments(show=show)

    # 1. Count any already-locked assignments (in case clear_existing=False)
    existing_counts = Counter(
        PartRequest.objects.filter(show=show, assigned=True)
        .values_list('participant_id', flat=True)
    )

    # 2. Load all candidate requests for unassigned parts in ONE query
    open_requests = list(
        PartRequest.objects.filter(
            show=show,
            assigned=False,
            part__participant__isnull=True,
        ).select_related('part', 'participant')
    )

    if not open_requests:
        return []

    # Map each unique unassigned SongPart to a column index (0 .. num_parts - 1)
    unique_parts = list({req.part_id: req.part for req in open_requests}.values())
    part_id_to_col = {part.id: idx for idx, part in enumerate(unique_parts)}
    num_parts = len(unique_parts)

    # Group requests by participant_id
    reqs_by_member = defaultdict(list)
    for req in open_requests:
        reqs_by_member[req.participant_id].append(req)

    # 3. Build "Member Slots" as rows in the cost matrix
    # If Alice has 4 open requests, she gets up to 4 slots: (Alice, slot 0), (Alice, slot 1), ...
    # Convex slot weights ensure everyone gets Slot 0 before anyone gets Slot 1, etc.
    slot_rows = []  # List of (participant_id, slot_number)
    for participant_id, member_reqs in reqs_by_member.items():
        # A member can at most be assigned to the number of distinct songs they requested
        max_possible_for_member = len({r.song_id for r in member_reqs})
        for slot_idx in range(max_possible_for_member):
            # Offset by existing_counts so members with 0 existing parts get lowest slot numbers
            effective_slot = existing_counts[participant_id] + slot_idx
            slot_rows.append((participant_id, effective_slot))

    num_rows = len(slot_rows)

    # 4. Populate the Cost Matrix (initialize impossible edges to a huge positive penalty)
    IMPOSSIBLE = 1e9
    cost_matrix = np.full((num_rows, num_parts), IMPOSSIBLE, dtype=np.float64)

    # Steeply decreasing rewards by slot number:
    # Slot 0 (0->1 part): -100,000
    # Slot 1 (1->2 parts): -10,000
    # Slot 2 (2->3 parts):  -1,000
    # Slot 3 (3->4 parts):    -100, etc.
    def slot_base_cost(effective_slot):
        return -100_000.0 / (10 ** min(effective_slot, 5))

    for row_idx, (participant_id, effective_slot) in enumerate(slot_rows):
        base = slot_base_cost(effective_slot)
        for req in reqs_by_member[participant_id]:
            col_idx = part_id_to_col[req.part_id]
            top_three_bonus = -5.0 if req.is_top_three else 0.0
            tie_breaker = random.uniform(0.0, 0.5)
            cost_matrix[row_idx, col_idx] = base + top_three_bonus + tie_breaker

    # 5. Solve the global assignment problem!
    row_ind, col_ind = linear_sum_assignment(cost_matrix)

    # Lookup helper: (participant_id, part_id) -> PartRequest
    req_lookup = {(req.participant_id, req.part_id): req for req in open_requests}

    # 6. Extract valid matches (ignoring any edges forced onto IMPOSSIBLE)
    # Also guard against assigning two parts on the same song to one member
    assigned_member_songs = set(
        PartRequest.objects.filter(show=show, assigned=True)
        .values_list('participant_id', 'song_id')
    )
    parts_to_update = []
    assigned_requests = []

    # Sort matches by lowest cost first so Slot 0 assignments are always honored first
    matches = sorted(
        zip(row_ind, col_ind),
        key=lambda rc: cost_matrix[rc[0], rc[1]]
    )

    for r, c in matches:
        if cost_matrix[r, c] >= IMPOSSIBLE / 2:
            continue

        participant_id, _ = slot_rows[r]
        part = unique_parts[c]
        req = req_lookup[(participant_id, part.id)]

        if (participant_id, req.song_id) in assigned_member_songs:
            continue

        assigned_member_songs.add((participant_id, req.song_id))
        part.participant_id = participant_id
        parts_to_update.append(part)

        req.assigned = True
        assigned_requests.append(req)

    # 7. Persist all assignments in two bulk queries
    if assigned_requests:
        SongPart.objects.bulk_update(parts_to_update, ['participant'])
        PartRequest.objects.bulk_update(assigned_requests, ['assigned'])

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
        SongPart.objects.filter(song__show=show).all().update(
            initial_assigment_lock=True,
            final_assigment_lock=False
        )
        show.save()
    else:
        show.initial_assigment_lock = False
        show.final_assigment_lock = False
        SongPart.objects.filter(song__show=show).update(
            initial_assigment_lock=False,
            final_assigment_lock=False
        )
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
