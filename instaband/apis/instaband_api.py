from django.db import transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.exceptions import PermissionDenied

from instaband.models import InstabandMember
from instaband.serializers import InstabandSerializer
from instaband.services.instabands import create_instaband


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
            serializer = InstabandSerializer(
                instabands,
                context={'user': request.user},
                many=True
            )
        else:
            serializer = InstabandSerializer(
                self.instaband,
                context={'user': request.user}
            )
        return Response(serializer.data)

    @transaction.atomic
    def post(self, request):
        serializer = InstabandSerializer(data=request.data, partial=True)

        if serializer.is_valid():
            instaband, membership = create_instaband(
                instaband_name=request.data['name'],
                user=request.user,
            )
            serializer = InstabandSerializer(
                instaband,
                context={'membership': membership}
            )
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

    def patch(self, request, slug):
        if not self.instaband_member.is_admin:
            raise PermissionDenied(message="must be admin to be here")
        serializer = InstabandSerializer(
            self.instaband,
            data=request.data,
            context={'membership': self.instaband_member},
            partial=True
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
