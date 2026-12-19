from . import helpers
from instaband.models import Instaband


class TestCreateInstaband(helpers.InstabandMemberTestCase):

    def test_unique_slug_generation(self):
        name = 'my first instaband'
        instaband_1 = Instaband.objects.create(
            name=name.upper()
        )

        instaband_2 = Instaband.objects.create(
            name=name
        )

        self.assertFalse(instaband_1.slug == instaband_2.slug)
