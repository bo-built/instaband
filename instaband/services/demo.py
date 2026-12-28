import csv
import random
import datetime
from datetime import timedelta
from django.db import transaction
from django.contrib.auth.models import User
from typing import TYPE_CHECKING

from instaband.models import Show

from usermanager.services import quick_upsert_user

from instaband.services.instabands import (
    create_instaband,
    add_user_to_instaband,
)
from instaband.services.shows import (
    add_song_to_show,
    add_part_to_song,
)
from instaband.services.part_requests import (
    add_member_request_to_song,
    get_top_three_for_participant,
    set_request_to_top_three,
)

if TYPE_CHECKING:
    from instaband.models import Instaband, InstabandMember


@transaction.atomic
def preload_demo_users_into_instaband(
    *,
    instaband: "Instaband",
    password: str
) -> list[InstabandMember]:
    instaband_members = []
    with open(
        "data/Demo Account Data - Users.csv",
        mode="r",
        newline="",
        encoding="utf-8"
    ) as file:
        reader = csv.DictReader(file)
        lines = list(reader)
        for line in lines:
            user = quick_upsert_user(
                email=line['email'],
                first_name=line['first_name'],
                last_name=line['last_name'],
                password=password
            )

            instaband_member = add_user_to_instaband(
                user=user,
                instaband=instaband
            )
            instaband_members.append(instaband_member)

    return instaband_members


@transaction.atomic
def preload_shows_into_instaband(*, instaband: "Instaband") -> list[Show]:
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
                    show = Show(
                        instaband=instaband,
                        name=current_show,
                        signup_deadline=signup_deadline,
                        show_date=show_date,
                        show_time=show_time,
                        description=line['Description'],
                    )
                    show.save()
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
def generate_demo_song_selections(*, show: Show) -> None:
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
def preload_demo_data(
    *,
    user: User,
    test_user_password: str,
    instaband: "Instaband" = None
) -> tuple[list[InstabandMember], list[Show]]:
    if not instaband:
        instaband, membership = create_instaband(user=user, instaband_name='Demo Band')

    instaband_members = preload_demo_users_into_instaband(
        instaband=instaband,
        password=test_user_password
    )
    shows = preload_shows_into_instaband(instaband=instaband)
    for show in shows:
        show.published = True
        show.save()
        generate_demo_song_selections(show=show)
    return (instaband_members, shows)
