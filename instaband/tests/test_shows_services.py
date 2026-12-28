import datetime
from datetime import timedelta
from django.core.exceptions import ValidationError

from . import helpers

from instaband.services.shows import (
    create_instaband_show,
    add_song_to_show,
    remove_song_from_show,
    add_part_to_song,
)


class TestInstbandCreateAndManageShowServices(helpers.InstabandPreSeededTestCase):
    def _create_show_and_add_songs(self):

        now = datetime.date.today()
        show_date = now + timedelta(days=30)
        signup_deadline = now + timedelta(days=15)
        self.show = create_instaband_show(
            instaband=self.instaband,
            show_name='Power Ballads 101',
            show_date=show_date,
            signup_deadline=signup_deadline,
        )

        self.added_songs = []
        for song in helpers.SONGS:
            self.added_songs.append(
                add_song_to_show(
                    title=song[1],
                    artist=song[0],
                    show=self.show
                )
            )

    def test_create_show_with_signup_deadline_after_show_date_raises_error(self):
        now = datetime.date.today()
        show_date = now + timedelta(days=15)
        signup_deadline = now + timedelta(days=30)

        with self.assertRaises(ValidationError):
            create_instaband_show(
                instaband=self.instaband,
                show_name='Power Ballads 101',
                show_date=show_date,
                signup_deadline=signup_deadline,
            )

    def test_create_show_with_past_show_date_raises_exception(self):
        now = datetime.date.today()
        show_date = now + timedelta(days=-1)
        signup_deadline = now + timedelta(days=5)
        with self.assertRaises(ValidationError):
            create_instaband_show(
                instaband=self.instaband,
                show_name='Wrapped Tour Summer 2027',
                signup_deadline=signup_deadline,
                show_date=show_date,
            )

    def test_create_show_with_past_signup_deadline_raises_exception(self):
        now = datetime.date.today()
        show_date = now + timedelta(days=10)
        signup_deadline = now + timedelta(days=-5)
        with self.assertRaises(ValidationError):
            create_instaband_show(
                instaband=self.instaband,
                show_name='Wrapped Tour Summer 2027',
                signup_deadline=signup_deadline,
                show_date=show_date,
            )

    def test_add_songs_to_show(self):
        self._create_show_and_add_songs()
        self.assertEqual(len(self.added_songs), self.show.songs.count())
        self.show.refresh_from_db()
        for song in helpers.SONGS:
            self.assertTrue(self.show.songs.filter(artist=song[0], title=song[1]).count() == 1)

    def test_remove_song_from_show(self):
        self._create_show_and_add_songs()
        remaining_songs = remove_song_from_show(
            show=self.show,
            song=self.added_songs[3]
        )
        self.assertEqual(remaining_songs.count(), len(self.added_songs) - 1)

    def test_add_part_to_song(self):
        self._create_show_and_add_songs()
        song = self.show.songs.all()[3]
        part_name = 'Tambourine'
        song_part = add_part_to_song(song=song, part_name=part_name)
        self.assertEqual(song_part.name, part_name)
        self.assertEqual(song_part.song, song)
