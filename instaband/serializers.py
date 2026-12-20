from rest_framework import serializers

from instaband import models


class InstabandMemberSerializer(serializers.HyperlinkedModelSerializer):

    class Meta:
        model = models.InstabandMember
        fields = [
            'pk',
            'user__email',
            'user__first_name',
            'user__last_name',
        ]


class ShowNestedSerializer(serializers.HyperlinkedModelSerializer):

    class Meta:
        model = models.Show
        fields = [
            'pk',
            'name',
            'signup_deadline',
            'show_status',
            'homepage_url',
            'api_url',
        ]


class InstabandSerializer(serializers.HyperlinkedModelSerializer):
    shows = ShowNestedSerializer(many=True)

    class Meta:
        model = models.Instaband
        fields = [
            'pk',
            'name',
            'slug',
            'api_url',
            'shows_api_url',
            'homepage_url',
            'shows',
        ]


class InstabandNestedSerializer(serializers.HyperlinkedModelSerializer):

    class Meta:
        model = models.Instaband
        fields = [
            'pk',
            'name',
            'slug',
            'api_url',
        ]


class SongPartSerializer(serializers.HyperlinkedModelSerializer):
    member = InstabandMemberSerializer(read_only=True)

    class Meta:
        model = models.SongPart

        fields = [
            'pk',
            'name',
            'api_url',
            'member',
        ]


class SongSerializer(serializers.HyperlinkedModelSerializer):
    parts = SongPartSerializer(many=True, read_only=True)

    class Meta:
        model = models.Song

        fields = [
            'pk',
            'artist',
            'title',
            'reference_link',
            'api_url',
            'song_parts_api_url',
            'parts',
            'new_part',
        ]


class ShowSerializer(serializers.HyperlinkedModelSerializer):
    instaband = InstabandNestedSerializer()
    songs = SongSerializer(many=True)

    class Meta:
        model = models.Show
        fields = [
            'pk',
            'name',
            'instaband',
            'signup_deadline',
            'show_time',
            'show_status',
            'homepage_url',
            'api_url',
            'songs_api_url',
            'songs',
        ]
