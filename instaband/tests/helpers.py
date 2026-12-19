from django.test import TestCase
from django.contrib.auth.models import User

from instaband import services


class InstabandUserTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.main_user = User.objects.create(
            username='DreamBoatAnnie',
            email='anne@heartband.com'
        )

        cls.other_user = User.objects.create(
            username='LittleQueen',
            email='nancy@heartband.com'
        )

        cls.instaband = services.create_instaband(
            user=cls.main_user,
            instaband_name='Private Audition'
        )
