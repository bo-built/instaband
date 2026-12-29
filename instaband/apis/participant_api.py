from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status

from instaband.models import InstabandInvitationKey
from instaband.permissions import InstabandAdminContextMixin
from instaband.serializers import (
    ParticipantSerializer,
    InstabandInvitationSerializer,
    InstabandSerializer,
)
from instaband.services.instabands import (
    create_instaband_invitation_key,
    accept_instaband_invitation,
)


class ParticipantApi(InstabandAdminContextMixin, APIView):
    def get(self, request, slug, participant_pk=None):
        if participant_pk:

            participant = get_object_or_404(
                self.instaband.members,
                pk=participant_pk
            )
            serializer = ParticipantSerializer(participant)
        else:
            serializer = ParticipantSerializer(self.instaband.members.all(), many=True)
        return Response(serializer.data)

    def patch(self, request, slug, participant_pk):
        participant = get_object_or_404(
            self.instaband.members,
            pk=participant_pk
        )
        if 'is_admin' in request.data and participant_pk is not self.instaband_member.pk:
            participant.is_admin = request.data['is_admin']
            participant.save()

        serializer = ParticipantSerializer(participant)
        return Response(serializer.data)

    def delete(self, request, slug, participant_pk):
        if participant_pk is not self.instaband_member.pk:
            self.instaband.members.filter(pk=participant_pk).delete()
            return Response({'status': 'ok', 'message': 'Participant deleted'})
        else:
            return Response(
                {
                    'status': 'error',
                    'message': "You can't delete yourself",
                },
                status=status.HTTP_400_BAD_REQUEST
            )


class MembershipInvitationApi(APIView):
    """ invitations FOR current user """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        invitations = InstabandInvitationKey.objects.filter(
            user_email__iexact=request.user.email
        ).all()
        serializer = InstabandInvitationSerializer(
            invitations,
            many=True,
        )

        return Response(serializer.data)

    def delete(self, request, pk):
        invitation = get_object_or_404(
            InstabandInvitationKey,
            user_email__iexact=request.user.email,
            pk=pk
        )
        invitation.delete()
        return Response({'status': 'ok', 'message': 'invitation declined'})

    def post(self, request, pk):
        invitation = get_object_or_404(
            InstabandInvitationKey,
            user_email__iexact=request.user.email,
            pk=pk
        )

        instaband = invitation.instaband

        try:
            accept_instaband_invitation(
                user=request.user,
                invitation=invitation
            )
            instaband_data = InstabandSerializer(instaband).data
            return Response(
                {
                    'status': 'ok',
                    'message': 'invitation accepted',
                    'instaband': instaband_data,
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


class ParticipantInvitationApi(InstabandAdminContextMixin, APIView):
    """ invitations TO a different user """
    def get(self, request, slug, pk=None):
        if pk:
            serializer = InstabandInvitationSerializer(
                self.instaband.invitations.filter(pk=pk).first(),
                context={'instaband': self.instaband}
            )
        else:
            serializer = InstabandInvitationSerializer(
                self.instaband.invitations.all(),
                many=True,
                context={'instaband': self.instaband}
            )

        return Response(serializer.data)

    def delete(self, request, slug, pk):
        self.instaband.invitations.filter(pk=pk).delete()
        return Response({'status': 'ok', 'message': 'invitation deleted'})

    def post(self, request, slug):

        serializer = InstabandInvitationSerializer(
            data=request.data,
            partial=True,
            context={'instaband': self.instaband}
        )

        if serializer.is_valid():
            invitation = create_instaband_invitation_key(
                invited_user_email=request.data['user_email'],
                instaband=self.instaband,
            )

            serializer = InstabandInvitationSerializer(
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
