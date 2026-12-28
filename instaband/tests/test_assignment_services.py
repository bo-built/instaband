
from . import helpers

from instaband.services.assignments import assign_requests_optimal


class TestDraftAssignmentServices(helpers.DraftPreseededTestCase):
    def test_draft_assignments(self):
        """ TODO: Force logical assigments via setup data.
            for now, just make sure it runs without breaking
        """
        draft_assignments = assign_requests_optimal(show=self.show)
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
