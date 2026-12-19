from datetime import timedelta
from django.utils import timezone

from . import helpers

from instaband.models import InstabandUser, InstabandInvitationKey
from instaband import services


class TestCreateInstaband(helpers.InstabandUserTestCase):
    def test_create_instaband(self):
        instaband = services.create_instaband(
            user=self.main_user,
            instaband_name='Barracuda Summer Jam 2027'
        )

        instaband_user = InstabandUser.objects.get(
            instaband=instaband,
            user=self.main_user
        )

        self.assertTrue(instaband_user.is_admin)

    def test_create_perpectual_invitation_key(self):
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
        expected_expires_at = timezone.now() + timedelta(days=7)
        self.assertEqual(invitation.expires_at.date(), expected_expires_at.date())

    def test_accept_valid_invitation(self):
        invitation = services.create_instaband_invitation_key(
            invited_user_email=self.other_user.email,
            instaband=self.instaband,
            expires_at_days=7
        )

        instaband_user = services.accept_instaband_invitation(
            user=self.other_user,
            token=str(invitation.token),
        )

        stale_invite = InstabandInvitationKey.objects.filter(
            user_email=self.other_user.email,
            token=invitation.token
        ).first()

        self.assertIsNone(stale_invite)
        self.assertEqual(instaband_user.user, self.other_user)
        self.assertEqual(instaband_user.instaband, self.instaband)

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
