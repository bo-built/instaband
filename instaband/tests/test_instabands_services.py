from . import helpers

from instaband.services.instabands import (
    create_instaband,
    create_instaband_invitation_key,
    accept_instaband_invitation,
)


class TestCreateInstabandServices(helpers.InstabandMemberTestCase):
    def test_create_instaband_generates_admin_instaband_member(self):
        instaband, instaband_member = create_instaband(
            user=self.main_user,
            instaband_name='Barracuda Summer Jam 2027',
        )
        self.assertEqual(instaband.name, 'Barracuda Summer Jam 2027')
        self.assertTrue(instaband_member.is_admin)


class TestInstbandInvitationServices(helpers.InstabandMemberTestCase):
    def test_create_perpetual_invitation_key(self):
        invitation = create_instaband_invitation_key(
            invited_user_email=self.other_user.email,
            instaband=self.instaband,
        )
        self.assertEqual(invitation.user_email, self.other_user.email)

    def test_accept_valid_invitation(self):
        invitation = create_instaband_invitation_key(
            invited_user_email=self.other_user.email,
            instaband=self.instaband,
        )

        instaband_member = accept_instaband_invitation(
            user=self.other_user,
            invitation=invitation,
        )

        self.assertEqual(instaband_member.user, self.other_user)
        self.assertEqual(instaband_member.instaband, self.instaband)
