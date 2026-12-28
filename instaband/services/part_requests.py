from django.db import transaction
from instaband.models import PartRequest
from instaband import exceptions
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from instaband.models import (
        Show,
        Song,
        SongPart,
        InstabandMember,
    )


@transaction.atomic
def add_member_request_to_song(
    *,
    song: "Song",
    song_part: "SongPart",
    participant: "InstabandMember"
) -> PartRequest:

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


def get_top_three_for_participant(
    *,
    show: "Show",
    participant: "InstabandMember"
) -> list[PartRequest]:
    return PartRequest.objects.filter(
        song__show=show,
        participant=participant,
        is_top_three=True,
    ).all()


def set_request_to_top_three(*, request: PartRequest) -> PartRequest:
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


def remove_item_from_top_three(*, request: PartRequest) -> PartRequest:
    request.is_top_three = False
    request.save()
    return request
