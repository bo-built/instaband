from datetime import timedelta
from django.utils import timezone
from django.core.exceptions import ValidationError
import random

from . import helpers

from instaband.models import InstabandMember, InstabandInvitationKey
from instaband import services
from instaband import exceptions


class TestCreateInstabandServices(helpers.InstabandMemberTestCase):
    def test_create_instaband(self):
        instaband = services.create_instaband(
            user=self.main_user,
            instaband_name='Barracuda Summer Jam 2027',
        )

        instaband_member = InstabandMember.objects.get(
            instaband=instaband,
            user=self.main_user
        )

        self.assertTrue(instaband_member.is_admin)


class TestInstbandInvitationServices(helpers.InstabandMemberTestCase):
    def test_create_perpetual_invitation_key(self):
        invitation = services.create_instaband_invitation_key(
            invited_user_email=self.other_user.email,
            instaband=self.instaband,
            expires_never=True
        )
        self.assertEqual(invitation.user_email, self.other_user.email)
        self.assertIsNone(invitation.expires_at)

    def test_create_invitation_that_expires_in_7_days(self):
        invitation = services.create_instaband_invitation_key(
            invited_user_email=self.other_user.email,
            instaband=self.instaband,
            expires_at_days=7
        )
        expected_expires_at = timezone.localdate() + timedelta(days=7)
        self.assertEqual(invitation.expires_at, expected_expires_at)

    def test_accept_valid_invitation(self):
        invitation = services.create_instaband_invitation_key(
            invited_user_email=self.other_user.email,
            instaband=self.instaband,
            expires_at_days=7
        )

        instaband_member = services.accept_instaband_invitation(
            user=self.other_user,
            token=str(invitation.token),
        )

        stale_invite = InstabandInvitationKey.objects.filter(
            user_email=self.other_user.email,
            token=invitation.token
        ).first()

        self.assertIsNone(stale_invite)
        self.assertEqual(instaband_member.user, self.other_user)
        self.assertEqual(instaband_member.instaband, self.instaband)

    def test_accept_expired_invitation(self):
        invitation = services.create_instaband_invitation_key(
            invited_user_email=self.other_user.email,
            instaband=self.instaband,
            expires_at_days=-7
        )
        with self.assertRaises(InstabandInvitationKey.DoesNotExist):
            services.accept_instaband_invitation(
                user=self.other_user,
                token=str(invitation.token),
            )

    def test_accept_invalid_invitation(self):
        services.create_instaband_invitation_key(
            invited_user_email=self.other_user.email,
            instaband=self.instaband,
            expires_at_days=-7
        )
        with self.assertRaises(InstabandInvitationKey.DoesNotExist):
            services.accept_instaband_invitation(
                user=self.other_user,
                token='sneakattack',
            )


class TestInstbandCreateAndManageShowServices(helpers.InstabandPreSeededTestCase):
    def _create_show_and_add_songs(self):

        now = timezone.localtime()
        show_time = now + timedelta(days=30)
        signup_deadline = now + timedelta(days=15)
        self.show = services.create_instaband_show(
            instaband=self.instaband,
            show_name='Power Ballads 101',
            show_time=show_time,
            signup_deadline=signup_deadline,
        )

        self.added_songs = []
        for song in helpers.SONGS:
            self.added_songs.append(
                services.add_song_to_show(
                    title=song[1],
                    artist=song[0],
                    show=self.show
                )
            )

    def test_create_show_without_signup_after_showtime(self):
        now = timezone.localtime()
        show_time = now + timedelta(days=15)
        signup_deadline = now + timedelta(days=30)

        with self.assertRaises(ValidationError):
            services.create_instaband_show(
                instaband=self.instaband,
                show_name='Power Ballads 101',
                show_time=show_time,
                signup_deadline=signup_deadline,
            )

    def test_create_show_with_past_expiration(self):
        now = timezone.localtime()
        show_time = now + timedelta(days=30)
        expected_expires_at = timezone.localdate() + timedelta(days=-14)
        with self.assertRaises(ValidationError):
            services.create_instaband_show(
                instaband=self.instaband,
                show_name='Wrapped Tour Summer 2027',
                signup_deadline=expected_expires_at,
                show_time=show_time,
            )

    def test_add_songs_to_show(self):
        self._create_show_and_add_songs()
        self.assertEqual(len(self.added_songs), self.show.songs.count())
        self.show.refresh_from_db()
        for song in helpers.SONGS:
            self.assertTrue(self.show.songs.filter(artist=song[0], title=song[1]).count() == 1)

    def test_remove_song_from_show(self):
        self._create_show_and_add_songs()
        remaining_songs = services.remove_song_from_show(
            show=self.show,
            song=self.added_songs[3]
        )
        self.assertEqual(remaining_songs.count(), len(self.added_songs) - 1)

    def test_add_bulk_parts_to_song(self):
        self._create_show_and_add_songs()
        song = self.show.songs.all()[3]
        parts_to_add = random.sample(helpers.SONG_PARTS, 5)
        song_parts = services.add_parts_to_song(song=song, parts=parts_to_add)
        self.assertEqual(len(song_parts), 5)


class TestSongRequestServices(helpers.ShowPreseededTestCase):

    def _generate_requests_for_member(self):
        request_songs = random.sample(self.songs, 6)
        self.requested_parts = []
        for song in request_songs:
            part = random.choice(song.parts.all())
            self.requested_parts.append(services.add_member_request_to_song(
                song=song,
                song_part=part,
                member=self.normal_member
            ))

    def test_add_request_to_song(self):
        song = random.choice(self.songs)
        part = random.choice(song.parts.all())
        request = services.add_member_request_to_song(
            song=song,
            song_part=part,
            member=self.normal_member
        )
        self.assertEqual(request.member, self.normal_member)
        self.assertEqual(request.part, part)
        self.assertEqual(request.song, song)

    def test_add_request_to_same_song(self):
        song = random.choice(self.songs)
        part_1 = song.parts.all()[3]
        part_2 = song.parts.all()[5]
        services.add_member_request_to_song(
            song=song,
            song_part=part_1,
            member=self.normal_member
        )

        services.add_member_request_to_song(
            song=song,
            song_part=part_2,
            member=self.normal_member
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
            services.set_request_to_top_three(request=request)

        member_top_three = services.get_top_three_for_member(
            show=self.show,
            member=self.normal_member
        )
        for request in requests:
            self.assertIn(request, member_top_three)

    def test_unset_top_three(self):
        self._generate_requests_for_member()
        request = random.choice(self.requested_parts)
        services.set_request_to_top_three(request=request)

    def test_set_top_three_capped_at_three(self):
        self._generate_requests_for_member()
        requests = random.sample(self.requested_parts, 4)
        for i in range(3):
            services.set_request_to_top_three(request=requests[i])

        with self.assertRaises(exceptions.LimitExceeded):
            services.set_request_to_top_three(request=requests[3])


class TestDraftAssignmentServices(helpers.DraftPreseededTestCase):
    def test_draft_assignments(self):
        """ TODO: Force logical assigments via setup data.
            for now, just make sure it runs without breaking
        """
        draft_assignments = services.draft_assignments(show=self.show)
        self.assertGreater(len(draft_assignments), 0)

        """
        for song in self.show.songs.all():
            print(f"{song.title}:")
            for part in song.parts.all():
                if part.member:
                    if part.top_three_request:
                        print(f"{part.name} assigned to {part.member.user.first_name} {part.member.user.last_name}*")  # noqa
                    else:
                        print(f"{part.name} assigned to {part.member.user.first_name} {part.member.user.last_name}")  # noqa
                else:
                    print(f"{part.name}: unassigned")
        """
