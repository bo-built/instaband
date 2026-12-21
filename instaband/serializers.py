from django.urls import reverse
from rest_framework import serializers

from instaband import models


class InstabandMemberSerializer(serializers.HyperlinkedModelSerializer):
    email = serializers.EmailField(source='user.email', read_only=True)
    first_name = serializers.CharField(source='user.first_name', read_only=True)
    last_name = serializers.CharField(source='user.last_name', read_only=True)

    class Meta:
        model = models.InstabandMember
        fields = [
            'pk',
            'email',
            'first_name',
            'last_name',
            'is_admin',
        ]


class InstabandInvitationKeySerializer(serializers.HyperlinkedModelSerializer):
    instaband_name = serializers.CharField(source='instaband.name', read_only=True)

    class Meta:
        model = models.InstabandInvitationKey
        fields = [
            'user_email',
            'token',
            'instaband_name',
            'expires_at',
            'relative_link',
            'accept_api',
            'decline_api',
            'delete_api',
        ]

    def validate(self, attrs):
        if self.instance is None:  # POST only
            instaband = self.context.get('instaband')
            user_email = attrs.get('user_email')

            if instaband and models.InstabandInvitationKey.objects.filter(
                instaband=instaband,
                user_email__iexact=user_email,
            ).exists():
                raise serializers.ValidationError({
                    'user_email': 'An invitation for this email already exists for this instaband.'
                })

            if instaband and models.InstabandMember.objects.filter(
                instaband=instaband,
                user__email__iexact=user_email,
            ).exists():
                raise serializers.ValidationError({
                    'user_email': 'This user is already in your instaband.'
                })

        return attrs


class ShowMicroSerializer(serializers.HyperlinkedModelSerializer):
    homepage_url = serializers.SerializerMethodField()
    api_url = serializers.SerializerMethodField()

    class Meta:
        model = models.Show
        fields = [
            'pk',
            'name',
            'published',
            'signup_deadline',
            'show_time',
            'show_status',
            'homepage_url',
            'api_url',
        ]

    def get_homepage_url(self, obj):
        return reverse(
            'instaband_show',
            kwargs={'slug': obj.instaband.slug, 'show_pk': obj.pk}
        )

    def get_api_url(self, obj):
        return reverse(
            'show_detail_api',
            kwargs={'slug': obj.instaband.slug, 'show_pk': obj.pk}
        )


class InstabandSerializer(serializers.HyperlinkedModelSerializer):
    members = InstabandMemberSerializer(many=True)
    invitations = InstabandInvitationKeySerializer(many=True)
    api_url = serializers.SerializerMethodField()
    shows_api_url = serializers.SerializerMethodField()
    homepage_url = serializers.SerializerMethodField()
    invitations_api_url = serializers.SerializerMethodField()
    shows = serializers.SerializerMethodField()

    class Meta:
        model = models.Instaband
        fields = [
            'pk',
            'name',
            'slug',
            'api_url',
            'shows_api_url',
            'homepage_url',
            'invitations_api_url',
            'shows',
            'members',
            'invitations',
        ]

    def get_api_url(self, obj):
        return reverse('insataband_detail_api', kwargs={'slug': obj.slug})

    def get_shows_api_url(self, obj):
        return reverse('show_api', kwargs={'slug': obj.slug})

    def get_homepage_url(self, obj):
        return reverse('instaband_detail', kwargs={'slug': obj.slug})

    def get_invitations_api_url(self, obj):
        return reverse('insataband_invitation_api', kwargs={'slug': obj.slug})

    def get_shows(self, obj):
        if self.context.get('membership') and self.context['membership'].is_admin:
            shows = obj.shows.all()
        else:
            shows = obj.shows.filter(published=True).all()
        return ShowMicroSerializer(shows, many=True).data


class InstabandMicroSerializer(serializers.HyperlinkedModelSerializer):
    api_url = serializers.SerializerMethodField()
    membership = serializers.SerializerMethodField()
    homepage_url = serializers.SerializerMethodField()

    class Meta:
        model = models.Instaband
        fields = [
            'pk',
            'name',
            'slug',
            'api_url',
            'homepage_url',
            'membership',
        ]

    def get_api_url(self, obj):
        return reverse('insataband_detail_api', kwargs={'slug': obj.slug})

    def get_membership(self, obj):
        if self.context.get('user'):
            return InstabandMemberSerializer(
                obj.members.filter(user=self.context.get('user')).first()
            ).data
        return None

    def get_homepage_url(self, obj):
        return reverse('instaband_detail', kwargs={'slug': obj.slug})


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


class SongMicroSerializer(serializers.HyperlinkedModelSerializer):

    class Meta:
        model = models.Song

        fields = [
            'pk',
            'artist',
            'title',
        ]


class ShowSerializer(serializers.HyperlinkedModelSerializer):
    instaband = InstabandMicroSerializer()
    songs = SongSerializer(many=True)
    api_url = serializers.SerializerMethodField()
    request_part_api_url = serializers.SerializerMethodField()
    homepage_url = serializers.SerializerMethodField()
    songs_api_url = serializers.SerializerMethodField()

    class Meta:
        model = models.Show
        fields = [
            'pk',
            'name',
            'instaband',
            'published',
            'signup_deadline',
            'show_time',
            'show_status',
            'homepage_url',
            'api_url',
            'songs_api_url',
            'request_part_api_url',
            'songs',
        ]

    def get_api_url(self, obj):
        return reverse(
            'show_detail_api',
            kwargs={'slug': obj.instaband.slug, 'show_pk': obj.pk}
        )

    def get_homepage_url(self, obj):
        return reverse(
            'instaband_show',
            kwargs={'slug': obj.instaband.slug, 'show_pk': obj.pk}
        )

    def get_songs_api_url(self, obj):
        return reverse(
            'song_api',
            kwargs={'slug': obj.instaband.slug, 'show_pk': obj.pk}
        )

    def get_request_part_api_url(self, obj):
        return reverse(
            'insataband_request_part_api',
            kwargs={'slug': obj.instaband.slug, 'show_pk': obj.pk}
        )


class MemberPartRequestSerializer(serializers.HyperlinkedModelSerializer):
    part = SongPartSerializer(read_only=True)
    song = SongMicroSerializer(read_only=True)

    class Meta:
        model = models.PartRequest

        fields = [
            'pk',
            'song',
            'part',
            'is_top_three',
        ]
