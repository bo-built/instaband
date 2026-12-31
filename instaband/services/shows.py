from django.conf import settings
from django.db import transaction
from typing import TYPE_CHECKING

from instaband.models import (
    Show,
    Song,
    SongPart
)

from instaband.utils import (
    validate_show_time_after_signup_deadline,
    validate_future_date,
)

from instaband.setlist_suggester import predict_instruments

if TYPE_CHECKING:
    from instaband.models import Instaband
    import datetime


def create_instaband_show(
        *,
        instaband: "Instaband",
        show_name: str,
        signup_deadline: "datetime.date",
        show_date: "datetime.date",
        show_time: "datetime.time | None" = None,
        description: str | None = None,
        venue_name: str | None = None,
        venue_address: str | None = None,
) -> Show:
    validate_show_time_after_signup_deadline(
        show_date=show_date,
        signup_deadline=signup_deadline
    )
    validate_future_date(target_date=show_date)
    validate_future_date(target_date=signup_deadline)

    new_show = Show.objects.create(
        name=show_name,
        instaband=instaband,
        signup_deadline=signup_deadline,
        show_date=show_date,
        show_time=show_time,
        description=description,
        venue_name=venue_name,
        venue_address=venue_address,
    )
    return new_show


@transaction.atomic
def add_song_to_show(
    *,
    show: Show,
    artist: str,
    title: str,
    generate_generic_parts: bool = True,
    reference_link: str = None,
    generate_ai_parts: bool = False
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
    if generate_ai_parts and hasattr(settings, "ANTHROPIC_API_KEY"):
        try:
            parts = predict_instruments(artist, title)
            for part in parts.parts:
                add_part_to_song(
                    song=song,
                    part_name=part
                )
        except Exception:
            for part in DEFAULT_PARTS:
                add_part_to_song(
                    song=song,
                    part_name=part
                )
    elif generate_generic_parts:
        for part in DEFAULT_PARTS:
            add_part_to_song(
                song=song,
                part_name=part
            )
    return song


def remove_song_from_show(*, show: Show, song: Song) -> list[Song]:
    song.delete()
    return show.songs


def add_part_to_song(*, song: Song, part_name: str) -> SongPart:
    part, created = song.parts.get_or_create(
        name=part_name
    )
    return part


@transaction.atomic
def add_parts_to_song(*, song: Song, parts: list[str]) -> list[SongPart]:
    song_parts = [
        SongPart(song=song, name=part_name)
        for part_name in parts
    ]
    return SongPart.objects.bulk_create(song_parts)


@transaction.atomic
def toggle_initial_show_lock(*, show: Show) -> Show:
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
def toggle_final_show_lock(*, show: Show) -> Show:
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
