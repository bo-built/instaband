import random
from datetime import date, timedelta
from django.test import TestCase
from django.contrib.auth.models import User

from instaband.services.instabands import (
    create_instaband,
    create_instaband_member,
)
from instaband.services.shows import (
    create_instaband_show,
    add_song_to_show,
)
from instaband.services.part_requests import (
    add_member_request_to_song,
    get_top_three_for_participant,
    set_request_to_top_three,
)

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

        cls.non_member_user = User.objects.create(
            username='WhiteWingDove',
            email='stevie@fwm.com',
            first_name='Stevie',
            last_name='Nicks',
        )

        cls.instaband, cls.main_instaband_member = create_instaband(
            user=cls.main_user,
            instaband_name='Private Audition',
        )


class InstabandPreSeededTestCase(InstabandMemberTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.admin_member = create_instaband_member(
            user=cls.main_user,
            instaband=cls.instaband,
            is_admin=True
        )
        cls.normal_member = create_instaband_member(
            user=cls.other_user,
            instaband=cls.instaband,
        )


class ShowPreseededTestCase(InstabandPreSeededTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

        now = date.today()
        show_date = now + timedelta(days=30)
        signup_deadline = now + timedelta(days=15)
        cls.show = create_instaband_show(
            instaband=cls.instaband,
            show_name='Power Ballads 101',
            show_date=show_date,
            signup_deadline=signup_deadline,
        )
        cls.songs = []
        for song in SONGS:
            song = add_song_to_show(
                title=song[1],
                artist=song[0],
                show=cls.show
            )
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
                create_instaband_member(
                    user=user,
                    instaband=cls.instaband,
                )
            )

        i = 0
        for ibu in cls.instaband_users:
            songs = random.sample(cls.songs, 5)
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
