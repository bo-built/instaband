from django.conf import settings
from pydantic import BaseModel
from pydantic_ai import Agent
from typing import Literal


def get_agent():
    if hasattr(settings, "ANTHROPIC_API_KEY"):
        return "anthropic:claude-haiku-5-5"
    return "test"


class SongSuggestion(BaseModel):
    title: str
    artist: str


class SetList(BaseModel):
    name: str
    songs: list[SongSuggestion]


song_agent = Agent(
    get_agent(),
    output_type=SetList,
    instructions=(
        "Suggest well-known songs that fit the user's theme. "
        "Only include songs with sung or rapped vocals. "
        "Never include instrumentals, even if they're strongly tied "
        "to the theme. "
        "Only include real songs and credit the best-known artist. "
        "In each response, include no more than one song per artist. "
        "Artists in the exclude list may appear again, but only with "
        "songs that aren't on that list."
    ),
)


def song_key(title, artist):
    return f"{title} - {artist}".casefold().strip()


def generate_set_list(theme, count=12, exclude=()):
    prompt = f"Theme: {theme}\nNumber of songs: {count}"
    if exclude:
        prompt += "\nDo not suggest any of these:\n" + "\n".join(exclude)

    set_list = song_agent.run_sync(prompt).output

    seen = {line.casefold().strip() for line in exclude}
    fresh = []
    for song in set_list.songs:
        key = song_key(song.title, song.artist)
        if key not in seen:
            fresh.append(song)
            seen.add(key)
    set_list.songs = fresh
    return set_list


PartName = Literal[
    "Vocals - Lead",
    "Vocals - Backup",
    "Rhythm Guitar",
    "Lead Guitar",
    "Bass",
    "Drums",
    "Keyboard or Piano",
    "Mandolin",
    "Banjo",
    "Ukulele",
    "Harmonica",
    "Horns",
    "Violin or Fiddle",
]


class Instrumentation(BaseModel):
    recognized: bool
    parts: list[PartName]


part_agent = Agent(
    get_agent(),
    output_type=Instrumentation,
    instructions=(
        "List the parts a band needs to perform the given artist's version "
        "of the song, based on the original studio recording. "
        "List each part once. "
        "If you don't know the song by that artist, set recognized to false "
        "and return no parts."
    ),
)


def predict_instruments(artist, title):
    result = part_agent.run_sync(f"Artist: {artist}\nTitle: {title}").output
    result.parts = list(dict.fromkeys(result.parts))
    return result
