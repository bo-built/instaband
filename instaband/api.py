from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.exceptions import PermissionDenied

from instaband.permissions import InstabandAdminContextMixin, InstabandMemberContextMixin
from instaband import serializers, services

from instaband.models import (
    InstabandMember,
    Instaband,
    InstabandInvitationKey,
    PartRequest,
)


class InstabandInvitationApi(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        invitations = InstabandInvitationKey.objects.filter(
            user_email__iexact=request.user.email,
        )
        serializer = serializers.InstabandInvitationKeySerializer(
            invitations,
            many=True
        )
        return Response(serializer.data)

    def post(self, request, slug):
        instaband = get_object_or_404(
            Instaband,
            slug=slug,
        )
        get_object_or_404(
            InstabandMember,
            instaband=instaband,
            user=request.user,
            is_admin=True
        )

        serializer = serializers.InstabandInvitationKeySerializer(
            data=request.data,
            partial=True,
            context={'instaband': instaband}
        )

        if serializer.is_valid():
            invitation = services.create_instaband_invitation_key(
                invited_user_email=request.data['user_email'],
                instaband=instaband,
                expires_never=True,
            )

            serializer = serializers.InstabandInvitationKeySerializer(
                invitation
            )
            return Response(
                serializer.data
            )
        else:
            return Response(
                {
                    'status': 'error',
                    'message': serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST
            )

    def delete(self, request, slug, token):
        instaband = get_object_or_404(
            Instaband,
            slug=slug,
        )
        get_object_or_404(
            InstabandMember,
            instaband=instaband,
            user=request.user,
            is_admin=True
        )

        invitation = get_object_or_404(
            InstabandInvitationKey,
            token=token
        )
        invitation.delete()
        return Response({'status': 'ok', 'message': 'invitation deleted'})


class InstabandAcceptInvitationApi(APIView):
    def post(self, request, token):
        invitation = get_object_or_404(
            InstabandInvitationKey,
            token=token,
            user_email__iexact=request.user.email
        )
        try:
            services.accept_instaband_invitation_with_valid_token(
                user=request.user,
                invitation=invitation
            )
            return Response({'status': 'ok', 'message': 'invitation accepted'})
        except Exception as exc:
            return Response(
                {
                    'status': 'error',
                    'message': str(exc),
                },
                status=status.HTTP_400_BAD_REQUEST
            )


class InstabandDeclineInvitationApi(APIView):
    def post(self, request, token):
        invitation = get_object_or_404(
            InstabandInvitationKey,
            token=token,
            user_email__iexact=request.user.email
        )
        invitation.delete()
        return Response({'status': 'ok', 'message': 'invitation declined'})


class InstabandApi(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)
        if kwargs.get('slug'):
            instaband_member_set = InstabandMember.objects.filter(user=request.user).all()
            self.instaband_member = get_object_or_404(
                instaband_member_set,
                instaband__slug=kwargs['slug']
            )
            self.instaband = self.instaband_member.instaband

    def get(self, request, slug=None):
        if not slug:
            instaband_member_instances = request.user.instaband_memberships.all()
            instabands = [imi.instaband for imi in instaband_member_instances]
            serializer = serializers.InstabandMetaDataSerializer(
                instabands,
                context={'user': request.user},
                many=True
            )
        else:
            serializer = serializers.InstabandSerializer(
                self.instaband,
                context={'membership': self.instaband_member}
            )
        return Response(serializer.data)

    def post(self, request):
        serializer = serializers.InstabandSerializer(data=request.data, partial=True)

        if serializer.is_valid():
            instaband = services.create_instaband(
                instaband_name=request.data['name'],
                user=request.user,
            )
            serializer = serializers.InstabandSerializer(instaband)
            return Response(serializer.data)
        else:
            return Response(
                {
                    'status': 'error',
                    'message': serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST
            )

    def patch(self, request, slug):
        if not self.instaband_member.is_admin:
            raise PermissionDenied(message="must be admin to be here")
        serializer = serializers.InstabandSerializer(
            self.instaband, data=request.data, partial=True)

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

    def delete(self, request, slug):
        if not self.instaband_member.is_admin:
            raise PermissionDenied(message="must be admin to be here")
        self.instaband.delete()
        return Response({'status': 'ok', 'message': 'Instaband deleted'})


class ShowApi(InstabandAdminContextMixin, APIView):
    def get(self, request, slug, show_pk=None):
        if self.show:
            serializer = serializers.ShowSerializer(self.show)
        else:
            if self.instaband_member.is_admin:
                shows = self.instaband.shows.all()
            else:
                shows = self.instaband.shows.filter(published=True).all()
            serializer = serializers.ShowMetaDataSerializer(shows, many=True)
        return Response(serializer.data)

    def post(self, request, slug):
        serializer = serializers.ShowMetaDataSerializer(data=request.data, partial=True)

        if serializer.is_valid():
            show = services.create_instaband_show(
                instaband=self.instaband,
                show_name=serializer.validated_data['name'],
                signup_deadline_date=serializer.validated_data.get('signup_deadline_date'),
                signup_deadline_time=serializer.validated_data.get('signup_deadline_time'),
                show_date=serializer.validated_data.get('show_date'),
                show_time=serializer.validated_data.get('show_time'),
            )
            serializer = serializers.ShowMetaDataSerializer(show)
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
        serializer = serializers.ShowMetaDataSerializer(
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


class SongApi(InstabandAdminContextMixin, APIView):

    def get(self, request, slug, show_pk=None, song_pk=None):
        if self.song:
            serializer = serializers.SongSerializer(self.song)
        else:
            serializer = serializers.SongSerializer(
                self.show.songs.all(),
                many=True
            )
        return Response(serializer.data)

    def post(self, request, slug, show_pk):
        # {"artist": "Adele", "title": "Rolling in the Deep"}
        # if not self.
        serializer = serializers.SongSerializer(data=request.data)
        if serializer.is_valid():
            song = services.add_song_to_show(
                show=self.show,
                artist=serializer.data['artist'],
                title=serializer.data['title'],
                reference_link=serializer.data.get('reference_link'),
            )
            serializer = serializers.SongSerializer(song)
            return Response(serializer.data)
        else:
            return Response(
                {
                    'status': 'error',
                    'message': serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST
            )

    def patch(self, request, slug, song_pk):
        serializer = serializers.SongSerializer(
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
        serializer = serializers.SongPartSerializer(
            self.song.parts.all(),
            many=True
        )
        return Response(serializer.data)

    def post(self, request, slug, show_pk, song_pk, part_pk=None):
        # {"name": "Cello"}
        serializer = serializers.SongPartSerializer(data=request.data, partial=True)
        if serializer.is_valid():
            part = services.add_part_to_song(
                song=self.song,
                part_name=serializer.validated_data['name']
            )
            serializer = serializers.SongPartSerializer(part)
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
        serializer = serializers.SongPartSerializer(
            self.part,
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

    def delete(self, request, slug, show_pk, song_pk, part_pk):
        self.part.delete()
        return Response({'status': 'ok', 'message': 'song part deleted'})


class SongRoleRequestApi(InstabandMemberContextMixin, APIView):
    def get(self, request, slug, show_pk):
        part_requests = serializers.MemberPartRequestSerializer(
            PartRequest.objects.filter(
                member=self.instaband_member,
                song__show=self.show,
            ).all(),
            many=True
        )
        return Response(part_requests.data)

    def post(self, request, slug, show_pk):
        if request.data.get('song_pk') and request.data.get('part_pk'):
            song = get_object_or_404(
                self.show.songs,
                pk=request.data['song_pk']
            )
            part = get_object_or_404(
                song.parts,
                pk=request.data['part_pk']
            )
            try:
                services.add_member_request_to_song(
                    song=song,
                    song_part=part,
                    member=self.instaband_member
                )
                part_requests = serializers.MemberPartRequestSerializer(
                    PartRequest.objects.filter(
                        member=self.instaband_member,
                        song__show=self.show,
                    ).all(),
                    many=True
                )
                return Response(
                    {
                        'message': 'request created',
                        'requests': part_requests.data
                    }
                )
            except Exception as exc:
                return Response(
                    {
                        'status': 'error',
                        'message': str(exc),
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

        else:
            return Response(
                {
                    'status': 'error',
                    'message': 'Expected: {"song_pk": <int:song_pk>, "part_pk": <int:part_pk}',
                },
                status=status.HTTP_400_BAD_REQUEST
            )

    def patch(self, request, slug, show_pk):
        if request.data.get('song_pk') and request.data.get('part_pk'):
            song = get_object_or_404(
                self.show.songs,
                pk=request.data['song_pk']
            )
            part = get_object_or_404(
                song.parts,
                pk=request.data['part_pk']
            )
            part_request = get_object_or_404(
                PartRequest,
                member=self.instaband_member,
                song=song,
                part=part
            )

            if part_request.is_top_three:
                services.remove_item_from_top_three(request=part_request)
            else:
                services.set_request_to_top_three(request=part_request)

            part_requests = serializers.MemberPartRequestSerializer(
                PartRequest.objects.filter(
                    member=self.instaband_member,
                    song__show=self.show,
                ).all(),
                many=True
            )
            return Response(
                {
                    'message': 'request updated',
                    'requests': part_requests.data
                }
            )
        else:
            return Response(
                {
                    'status': 'error',
                    'message': 'Expected: {"song_pk": <int:song_pk>, "part_pk": <int:part_pk}',
                },
                status=status.HTTP_400_BAD_REQUEST
            )

    def delete(self, request, slug, show_pk):
        if request.data.get('song_pk') and request.data.get('part_pk'):
            song = get_object_or_404(
                self.show.songs,
                pk=request.data['song_pk']
            )
            part = get_object_or_404(
                song.parts,
                pk=request.data['part_pk']
            )

            PartRequest.objects.filter(
                member=self.instaband_member,
                song=song,
                part=part
            ).first().delete()

            part_requests = serializers.MemberPartRequestSerializer(
                PartRequest.objects.filter(
                    member=self.instaband_member,
                    song__show=self.show,
                ).all(),
                many=True
            )
            return Response(
                {
                    'message': 'request cancelled',
                    'requests': part_requests.data
                }
            )
        else:
            return Response(
                {
                    'status': 'error',
                    'message': 'Expected: {"song_pk": <int:song_pk>, "part_pk": <int:part_pk}',
                },
                status=status.HTTP_400_BAD_REQUEST
            )


class SongDraftApi(InstabandAdminContextMixin, APIView):
    def get(self, request, slug, show_pk):
        participants = self.show.participating_members
        serializer = serializers.ShowParticipantSerializer(
            participants,
            context={'show': self.show},
            many=True
        )

        return Response(serializer.data)

    def put(self, request, slug, show_pk):
        services.draft_assignments(show=self.show)
        serializer = serializers.ShowSerializer(self.show)
        return Response(serializer.data)

    def patch(self, request, slug, show_pk):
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
        else:
            assignee = None
        part.member = assignee
        part.save()
        part.refresh_from_db()

        serializer = serializers.SongPartSerializer(part)
        return Response(serializer.data)