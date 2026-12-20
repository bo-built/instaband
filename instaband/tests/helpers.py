import random
from datetime import timedelta
from django.utils import timezone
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
    ('Cyndi Lauper', 'I Drove all Night'),
    ('Paula Abdul', 'Rush Rush'),
    ('Laura Branigan', 'Gloria'),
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

OTHER_MEMBERS = [
    ('kathleen.hanna@example.com', 'Kathleen', 'Hanna'),
    ('corin.tucker@example.org', 'Corin', 'Tucker'),
    ('carrie.brownstein@example.net', 'Carrie', 'Brownstein'),
    ('janet.weiss@example.com', 'Janet', 'Weiss'),
    ('tobi.vail@example.org', 'Tobi', 'Vail'),
    ('kathi.wilcox@example.net', 'Kathi', 'Wilcox'),
    ('allison.wolfe@example.com', 'Allison', 'Wolfe'),
    ('molly.neuman@example.org', 'Molly', 'Neuman'),
    ('kim.deal@example.net', 'Kim', 'Deal'),
    ('kim.gordon@example.com', 'Kim', 'Gordon'),
    ('pj.harvey@example.org', 'Polly Jean', 'Harvey'),
    ('liz.phair@example.net', 'Liz', 'Phair'),
    ('mitski.miyawaki@example.com', 'Mitski', 'Miyawaki'),
    ('michelle.zauner@example.org', 'Michelle', 'Zauner'),
    ('annie.clark@example.net', 'Annie', 'Clark'),
    ('courtney.barnett@example.com', 'Courtney', 'Barnett'),
    ('adrianne.lenker@example.org', 'Adrianne', 'Lenker'),
    ('sharon.vanetten@example.net', 'Sharon', 'Van Etten'),
]


class InstabandMemberTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.main_user = User.objects.create(
            username='DreamBoatAnnie',
            email='anne@heartband.com',
            first_name='Anne',
            last_name='Wilson',
        )

        cls.other_user = User.objects.create(
            username='LittleQueen',
            email='nancy@heartband.com',
            first_name='Nancy',
            last_name='Wilson',
        )

        cls.instaband = services.create_instaband(
            user=cls.main_user,
            instaband_name='Private Audition',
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

        now = timezone.localtime()
        show_time = now + timedelta(days=30)
        signup_deadline = now + timedelta(days=15)
        cls.show = services.create_instaband_show(
            instaband=cls.instaband,
            show_name='Power Ballads 101',
            show_time=show_time,
            signup_deadline=signup_deadline,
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


class DraftPreseededTestCase(ShowPreseededTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

        users = []
        for user in OTHER_MEMBERS:
            users.append(
                User.objects.create(
                    username=user[0],
                    email=user[0],
                    first_name=user[1],
                    last_name=user[2],
                )
            )
        cls.instaband_users = [cls.admin_member, cls.normal_member, ]
        for user in users:
            cls.instaband_users.append(
                services.create_instaband_member(
                    user=user,
                    instaband=cls.instaband,
                )
            )

        i = 0
        for ibu in cls.instaband_users:
            songs = random.sample(cls.songs, 5)
            for song in songs:
                part = random.choice(song.parts.all())
                request = services.add_member_request_to_song(
                    song=song,
                    song_part=part,
                    member=ibu
                )
                current_top_three = services.get_top_three_for_member(
                    show=song.show,
                    member=ibu
                )
                if i % 3 == 0 and current_top_three.count() < 3:
                    services.set_request_to_top_three(request=request)
                i += 1