from datetime import date

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from instaband.permissions import InstabandAdminContextMixin
from instaband.serializers import ShowSerializer
from instaband.services import create_instaband_show


class ShowApi(InstabandAdminContextMixin, APIView):
    def get(self, request, slug, show_pk=None):
        if self.show:
            serializer = ShowSerializer(self.show)
        else:
            if self.instaband_member.is_admin:
                shows = self.instaband.shows.all()
            else:
                shows = self.instaband.shows.filter(published=True).all()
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


class UpcomingShowsApi(InstabandAdminContextMixin, APIView):
    def get(self, request, slug):
        if self.instaband_member.is_admin:
            shows = self.instaband.shows.filter(
                show_date__gte=date.today()
            ).all()
        else:
            shows = self.instaband.shows.filter(
                show_date__gte=date.today(),
                published=True
            ).all()
        serializer = ShowSerializer(shows, many=True)
        return Response(serializer.data)
