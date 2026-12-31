from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from instaband.permissions import InstabandAdminContextMixin
from instaband.serializers import (
    ShowSerializer,
    ParticipantSerializer,
    SongRequestSerializer,
    SongPartSerializer
)
from instaband.models import Show
from instaband.services.shows import create_instaband_show
from instaband.services.assignments import assign_requests_optimal, clear_unlocked_assignments
from instaband.services.shows import (
    toggle_initial_show_lock,
    toggle_final_show_lock,
)


class ShowApi(InstabandAdminContextMixin, APIView):
    def get(self, request, slug, show_pk=None):
        if self.show:
            serializer = ShowSerializer(self.show)
        else:
            if self.instaband_member.is_admin:
                shows = self.instaband.shows.all(
                    state__lt=Show.State.OVER,
                )
            else:
                shows = self.instaband.shows.filter(
                    state__gte=Show.State.PUBLISHED,
                    state__lt=Show.State.OVER,
                ).all()
            serializer = ShowSerializer(shows, many=True)
        return Response(serializer.data)

    def post(self, request, slug):
        serializer = ShowSerializer(data=request.data, partial=True)

        if serializer.is_valid():
            show = create_instaband_show(
                instaband=self.instaband,
                show_name=serializer.validated_data['name'],
                signup_deadline=serializer.validated_data.get('signup_deadline'),
                show_date=serializer.validated_data.get('show_date'),
                show_time=serializer.validated_data.get('show_time'),
                venue_name=serializer.validated_data.get('venue_name'),
                venue_address=serializer.validated_data.get('venue_address'),
            )
            serializer = ShowSerializer(show)
            return Response(serializer.data)
        else:
            return Response(
                {
                    'status': 'error',
                    'message': serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST
            )

    def patch(self, request, slug, show_pk):
        serializer = ShowSerializer(
            self.show,
            data=request.data,
            partial=True,
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        else:
            return Response(
                {
                    'status': 'error',
                    'message': serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST
            )

    def delete(self, request, slug, show_pk):
        self.show.delete()
        return Response({'status': 'ok', 'message': 'show deleted'})


class ShowStateApi(InstabandAdminContextMixin, APIView):
    def post(self, request, slug, show_pk, direction):
        if direction == 'forward':
            self.show.advance_state()
        elif direction == 'backward':
            self.show.retreat_state()
        self.show.refresh_from_db()
        serializer = ShowSerializer(self.show)
        return Response(serializer.data)


class UpcomingShowsApi(InstabandAdminContextMixin, APIView):
    def get(self, request, slug):
        if self.instaband_member.is_admin:
            shows = self.instaband.shows.filter(
                state__lt=Show.State.OVER,
            ).all()
        else:
            shows = self.instaband.shows.filter(
                state__gte=Show.State.PUBLISHED,
                state__lt=Show.State.OVER,
            ).all()
        serializer = ShowSerializer(shows, many=True)
        return Response(serializer.data)


class ShowParticipantApi(InstabandAdminContextMixin, APIView):
    def get(self, request, slug, show_pk):
        participants = self.show.participating_members
        return Response(ParticipantSerializer(participants, many=True).data)


class SongDraftApi(InstabandAdminContextMixin, APIView):

    def put(self, request, slug, show_pk):
        """ does a bulk update of assignments """
        if request.GET.get('phase') == 'fill-in':
            assigned_requests = assign_requests_optimal(
                show=self.show,
                clear_existing=False
            )
        else:
            assigned_requests = assign_requests_optimal(
                show=self.show,
                clear_existing=True
            )

        results = SongRequestSerializer(assigned_requests, many=True).data
        return Response(results)

    def delete(self, request, slug, show_pk):
        """ clears ALL assignments """
        clear_unlocked_assignments(show=self.show)
        return Response({'status': 'ok'})

    def patch(self, request, slug, show_pk, part_pk):
        """ sets, swaps, or deletes a SINGLE part assignent """
        assignee_pk = request.data.get('assignee_pk')
        song = get_object_or_404(
            self.show.songs,
            pk=request.data.get('song_pk')
        )

        part = get_object_or_404(
            song.parts,
            pk=request.data.get('part_pk')
        )

        if assignee_pk:
            assignee = get_object_or_404(
                self.instaband.members,
                pk=assignee_pk
            )
            part.is_locked = True
        else:
            assignee = None
            part.is_locked = False
        part.participant = assignee
        part.save()
        part_data = SongPartSerializer(part).data
        return Response(part_data)


class ShowLockApi(InstabandAdminContextMixin, APIView):

    def patch(self, request, slug, show_pk):
        if request.data.get('lock'):
            # {"lock": "initial"}
            if request.data['lock'] == 'initial':
                show = toggle_initial_show_lock(show=self.show)
            # {"lock": "final"}
            elif request.data['lock'] == 'final':
                show = toggle_final_show_lock(show=self.show)

            serializer = ShowSerializer(
                show,
            )
            return Response(serializer.data)
        else:
            return Response(
                {
                    'status': 'error',
                    'message': 'expected either "lock": "initial" or "lock": "final"',
                },
                status=status.HTTP_400_BAD_REQUEST
            )
