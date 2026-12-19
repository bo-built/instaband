import random
from django.test import TestCase
from django.contrib.auth.models import User

from instaband import services

SONGS = [
    ('Patti Smith', 'Because the Night'),
    ('Pat Benatar', 'We Belong'),
    ('Mariah Carey', 'Hero'),
    ('Toni Braxton', 'Un-Break My Heart'),
    ('Whitney Houston', 'I Will Always Love You'),
    ('Janis Joplin', 'Piece of My Heart'),
    ('The Pretenders', "I'll Stand by You"),
    ('Heart', 'Alone'),
    ('Bonnie Tyler', 'Total Eclipse of the Heart'),
    ('Reba McEntire', 'Does She Love You'),
]

SONG_PARTS = [
    'Electric Guitar - lead',
    'Electric Guitar - rhythm',
    'Acoustic Guitar - lead',
    'Acoustic Guitar - rhythm',
    'Drums',
    'Bass',
    'Vocals - lead',
    'Vocals - backup',
    'Keys',
    'Misc. percussion',
    'Concertina',
    'Violin / Fiddle',
    'Other strings',
    'Ukulele / other folk strings',
    'Harmonica',
]


class InstabandMemberTestCase(TestCase):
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


class InstabandPreSeededTestCase(InstabandMemberTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.admin_member = services.create_instaband_member(
            user=cls.main_user,
            instaband=cls.instaband,
            is_admin=True
        )
        cls.normal_member = services.create_instaband_member(
            user=cls.other_user,
            instaband=cls.instaband,
        )


class ShowPreseededTestCase(InstabandPreSeededTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.show = services.create_instaband_show(
            instaband=cls.instaband,
            show_name='Power Ballads 101'
        )
        cls.songs = []
        for song in SONGS:
            song = services.add_song_to_show(
                title=song[1],
                artist=song[0],
                show=cls.show
            )
            parts_to_add = random.sample(SONG_PARTS, 7)
            services.add_parts_to_song(song=song, parts=parts_to_add)
            cls.songs.append(song)
