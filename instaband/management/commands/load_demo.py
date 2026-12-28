import getpass
import secrets
import string
from django.utils.termcolors import make_style
from django.core.management.base import BaseCommand

from instaband.services.demo import preload_demo_data
from instaband.services.instabands import create_instaband
from usermanager.services import (
    find_user_by_email,
    quick_create_superuser,
    quick_create_user
)

INFO_STYLE = blue_style = make_style(fg="blue", opts=("bold",))


def generate_password(length=20):
    characters = (
        string.ascii_letters +
        string.digits +
        string.punctuation
    )

    return ''.join(
        secrets.choice(characters) for _ in range(length)
    )


class Command(BaseCommand):
    help = "Loads a CSV file of starter items into the catalogue for a user."

    def add_arguments(self, parser):
        # Positional argument (required)
        parser.add_argument(
            "email",
            nargs="?",
            type=str,
            default=None,
            help="The email of the user (optional)",
        )
        parser.add_argument(
            "instaband",
            nargs="?",
            type=str,
            default=None,
            help="The instaband to load with data (optional)",
        )

    def handle(self, *args, **options):
        email = options.get('email')
        while not email:
            email = input("Enter a user email address: ").strip()
        user = find_user_by_email(email)
        if not user:
            create_user = input("User not found, create it? [y/n]: ").strip()
            if create_user.lower() == 'y':
                passwords_match = False
                password = None
                confirm_password = None
                while not passwords_match:
                    password = getpass.getpass("Enter password: ")
                    confirm_password = getpass.getpass("Confirm password: ")

                    passwords_match = password == confirm_password

                    if not passwords_match:
                        self.stdout.write(self.style.ERROR("Password doesn't match."))

                self.stdout.write(self.style.SUCCESS("Passwords match."))
                is_super = input("Make them a superuser? [y/n]: ").strip()

                if is_super.lower() == 'y':
                    user = quick_create_superuser(email=email, password=password)
                else:
                    user = quick_create_user(email=email, password=password)

                self.stdout.write(self.style.SUCCESS("User created."))

            else:
                self.stdout.write(self.style.ERROR("No user found."))

        instaband_name = options.get('instaband')
        while not instaband_name:
            instaband_name = input("Enter an instaband name: ").strip()

        instaband_membership = user.instaband_memberships.filter(
            instaband__name__iexact=instaband_name).first()

        if not instaband_membership:
            instaband, membership = create_instaband(user=user, instaband_name=instaband_name)
            self.stdout.write(INFO_STYLE("Created Instaband."))
        else:
            instaband = instaband_membership.instaband
            self.stdout.write(INFO_STYLE("Located Instaband."))

        test_user_password = generate_password()

        self.stdout.write(INFO_STYLE("Creating Users and Shows."))
        preload_demo_data(user=user, instaband=instaband, test_user_password=test_user_password)
        self.stdout.write(self.style.SUCCESS("Done."))
        self.stdout.write(
            INFO_STYLE(
                f"You can log in to any test user using email and password {test_user_password}"
            )
        )

