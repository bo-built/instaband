from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from instaband.permissions import InstabandAdminContextMixin, InstabandMemberContextMixin
from instaband.serializers import (
    SongSerializer,
    SongPartSerializer,
    SongRequestSerializer,
)

from instaband.services.shows import (
    add_song_to_show,
    add_part_to_song,
)
from instaband.services.part_requests import (
    add_member_request_to_song,
    remove_item_from_top_three,
    set_request_to_top_three,
)
from instaband.models import SongPart, PartRequest


class SongApi(InstabandAdminContextMixin, APIView):

    def get(self, request, slug, show_pk=None, song_pk=None):
        if self.song:
            serializer = SongSerializer(
                self.song,
                context={'participant': self.instaband_member},
            )
        else:
            serializer = SongSerializer(
                self.show.songs.all(),
                context={'participant': self.instaband_member},
                many=True
            )
        return Response(serializer.data)

    def post(self, request, slug, show_pk):
        # {"artist": "Yeah Yeah Yeahs", "title": "Maps"}
        serializer = SongSerializer(data=request.data)
        if serializer.is_valid():
            song = add_song_to_show(
                show=self.show,
                artist=serializer.validated_data['artist'],
                title=serializer.validated_data['title'],
                reference_link=serializer.validated_data.get('reference_link'),
                generate_ai_parts=True,
            )
            serializer = SongSerializer(song)
            return Response(serializer.data)
        else:
            return Response(
                {
                    'status': 'error',
                    'message': serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST
            )

    def patch(self, request, slug, show_pk, song_pk):
        serializer = SongSerializer(
            self.song,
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

    def delete(self, request, slug, show_pk, song_pk):
        self.song.delete()
        return Response({'status': 'ok', 'message': 'song deleted'})


class SongPartApi(InstabandAdminContextMixin, APIView):
    def get(self, request, slug, show_pk, song_pk, part_pk=None):
        if part_pk:
            part = get_object_or_404(
                self.song.parts,
                pk=part_pk
            )
            serializer = SongPartSerializer(part)
        else:
            serializer = SongPartSerializer(
                self.song.parts.all(),
                many=True
            )
        return Response(serializer.data)

    def post(self, request, slug, show_pk, song_pk, part_pk=None):
        # {"name": "Cello"}
        serializer = SongPartSerializer(data=request.data, partial=True)
        if serializer.is_valid():
            part = add_part_to_song(
                song=self.song,
                part_name=serializer.validated_data['name']
            )
            serializer = SongPartSerializer(part)
            return Response(serializer.data)
        else:
            return Response(
                {
                    'status': 'error',
                    'message': serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST
            )

    def patch(self, request, slug, show_pk, song_pk, part_pk):
        editable_data = {
            'name': request.data.get('name')
        }
        serializer = SongPartSerializer(
            self.part,
            data=editable_data,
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

    def delete(self, request, slug, show_pk, song_pk, part_pk):
        self.part.delete()
        return Response({'status': 'ok', 'message': 'song part deleted'})


class RoleRequestApi(InstabandMemberContextMixin, APIView):
    def put(self, request, slug, show_pk, song_pk, part_pk):
        part = get_object_or_404(SongPart, pk=part_pk)
        part_is_requestable = (
            self.song.show.signup_is_open or
            (self.show.initial_assigment_lock and not self.part.participant)
        )
        if not part_is_requestable:
            return Response(
                {
                    'status': 'error',
                    'message': 'the show for this song is not open for signups.',
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        part_request = add_member_request_to_song(
            song=self.song,
            song_part=part,
            participant=self.instaband_member
        )
        return Response(SongRequestSerializer(part_request).data)

    def patch(self, request, slug, show_pk, song_pk, part_pk):
        part = get_object_or_404(SongPart, pk=part_pk)
        part_is_requestable = (
            self.song.show.signup_is_open or
            (self.show.initial_assigment_lock and not self.part.participant)
        )
        if not part_is_requestable:
            return Response(
                {
                    'status': 'error',
                    'message': 'the show for this song is not open for signups.',
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        part_request = get_object_or_404(
            PartRequest,
            participant=self.instaband_member,
            part=part,
        )

        if part_request.is_top_three:
            remove_item_from_top_three(request=part_request)
        else:
            try:
                set_request_to_top_three(request=part_request)
            except Exception as exc:
                return Response(
                    {
                        'status': 'error',
                        'message': exc.message,
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
        return Response(SongRequestSerializer(part_request).data)


class RoleLockApi(InstabandAdminContextMixin, APIView):
    def patch(self, request, slug, show_pk, part_pk):
        part = get_object_or_404(SongPart, pk=part_pk)
        part.is_locked = not part.is_locked
        part.save()
        serializer = SongPartSerializer(part)
        return Response(serializer.data)
