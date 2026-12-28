import networkx as nx
from collections import Counter, defaultdict
from django.db import transaction
from typing import TYPE_CHECKING

from instaband.models import (
    SongPart,
    PartRequest
)

if TYPE_CHECKING:
    from instaband.models import Show


@transaction.atomic
def sync_request_assignments(*, show: "Show") -> None:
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
def clear_unlocked_assignments(*, show: "Show") -> None:
    sync_request_assignments(show=show)
    for song in show.songs.all():
        song.parts.filter(is_locked=False).all().update(participant=None)


@transaction.atomic
def assign_requests_optimal(*, show: "Show", clear_existing: bool = True) -> list[PartRequest]:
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
