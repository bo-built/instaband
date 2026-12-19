from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from rest_framework import status

from instaband import serializers, services


class AuthenticatedApiView(APIView):
    def get_permissions(self):
        return [IsAuthenticated()]


class InstabandApi(AuthenticatedApiView):
    def get(self, request, slug=None):
        if not slug:
            instaband_member_instances = request.user.instabandmember_set.all()
            instabands = [imi.instaband for imi in instaband_member_instances]
            serializer = serializers.Instaband(instabands, many=True)
        else:
            instaband_member_instance = get_object_or_404(
                request.user.instabandmember_set,
                instaband__slug=slug
            )
            instaband = instaband_member_instance.instaband
            serializer = serializers.Instaband(instaband)
        return Response(serializer.data)

    def post(self, request):
        serializer = serializers.Instaband(data=request.data, partial=True)

        if serializer.is_valid():
            instaband = services.create_instaband(
                instaband_name=request.data['name'],
                user=request.user,
            )
            serializer = serializers.Instaband(instaband)
            return Response(serializer.data)
        else:
            return Response(
                {
                    'status': 'error',
                    'message': serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST
            )