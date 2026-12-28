import random

from . import helpers

from instaband.services.part_requests import (
    add_member_request_to_song,
    set_request_to_top_three,
    get_top_three_for_participant,
)
from instaband import exceptions


class TestSongRequestServices(helpers.ShowPreseededTestCase):

    def _generate_requests_for_member(self):
        request_songs = random.sample(self.songs, 6)
        self.requested_parts = []
        for song in request_songs:
            part = random.choice(song.parts.all())
            self.requested_parts.append(add_member_request_to_song(
                song=song,
                song_part=part,
                participant=self.normal_member
            ))

    def test_add_request_to_song(self):
        song = random.choice(self.songs)
        part = random.choice(song.parts.all())
        request = add_member_request_to_song(
            song=song,
            song_part=part,
            participant=self.normal_member
        )
        self.assertEqual(request.participant, self.normal_member)
        self.assertEqual(request.part, part)
        self.assertEqual(request.song, song)

    def test_add_request_to_same_song(self):
        song = random.choice(self.songs)
        part_1 = song.parts.all()[3]
        part_2 = song.parts.all()[5]
        add_member_request_to_song(
            song=song,
            song_part=part_1,
            participant=self.normal_member
        )

        add_member_request_to_song(
            song=song,
            song_part=part_2,
            participant=self.normal_member
        )

        song_requests = self.normal_member.requests.filter(
            song=song
        )

        self.assertEqual(song_requests.count(), 1)

        song_request = song_requests.first()
        self.assertEqual(song_request.part, part_2)

    def test_set_top_three(self):
        self._generate_requests_for_member()
        requests = random.sample(self.requested_parts, 3)
        for request in requests:
            set_request_to_top_three(request=request)

        member_top_three = get_top_three_for_participant(
            show=self.show,
            participant=self.normal_member
        )
        for request in requests:
            self.assertIn(request, member_top_three)

    def test_unset_top_three(self):
        self._generate_requests_for_member()
        request = random.choice(self.requested_parts)
        set_request_to_top_three(request=request)

    def test_set_top_three_capped_at_three(self):
        self._generate_requests_for_member()
        requests = random.sample(self.requested_parts, 4)
        for i in range(3):
            set_request_to_top_three(request=requests[i])

        with self.assertRaises(exceptions.LimitExceeded):
            set_request_to_top_three(request=requests[3])
