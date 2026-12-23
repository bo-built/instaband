from datetime import date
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


class ShowMetaDataSerializer(serializers.HyperlinkedModelSerializer):
    homepage_url = serializers.SerializerMethodField()
    api_url = serializers.SerializerMethodField()

    class Meta:
        model = models.Show
        fields = [
            'pk',
            'name',
            'description',
            'published',
            'signup_deadline',
            'show_date',
            'show_time',
            'homepage_url',
            'api_url',
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        today = date.today()
        errors = {}

        for field, value in attrs.items():
            if field.endswith('_date') and value is not None:
                if value <= today:
                    errors[field] = f'{field} Date must be in the future.'

        if attrs.get('signup_deadline') and attrs.get('show_date'):
            if attrs['show_date'] <= attrs['signup_deadline']:
                errors['show_date'] = 'Signup deadline must be earlier than show date'

        if errors:
            raise serializers.ValidationError(errors)

        return attrs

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
        return ShowMetaDataSerializer(shows, many=True).data


class InstabandMetaDataSerializer(serializers.HyperlinkedModelSerializer):
    api_url = serializers.SerializerMethodField()
    membership = serializers.SerializerMethodField()
    homepage_url = serializers.SerializerMethodField()
    upcoming_shows = serializers.SerializerMethodField()

    class Meta:
        model = models.Instaband
        fields = [
            'pk',
            'name',
            'slug',
            'api_url',
            'homepage_url',
            'membership',
            'upcoming_shows',
        ]

    def get_upcoming_shows(self, obj):
        today = date.today()
        member = obj.members.filter(user=self.context.get('user')).first()
        if member.is_admin:
            shows = obj.shows.filter(signup_deadline__gte=today).all()
        else:
            shows = obj.shows.filter(signup_deadline__gte=today, published=True).all()
        return ShowMetaDataSerializer(shows, many=True).data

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


class SongRequestSerializer(serializers.HyperlinkedModelSerializer):
    member = InstabandMemberSerializer()

    class Meta:
        model = models.PartRequest

        fields = [
            'pk',
            'member',
            'is_top_three',
        ]


class SongPartSerializer(serializers.HyperlinkedModelSerializer):
    member = InstabandMemberSerializer(read_only=True)
    requests = SongRequestSerializer(many=True)

    class Meta:
        model = models.SongPart

        fields = [
            'pk',
            'name',
            'api_url',
            'requests',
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
            'reference_link',
        ]


class ShowSerializer(serializers.HyperlinkedModelSerializer):
    songs = SongSerializer(many=True)
    api_url = serializers.SerializerMethodField()
    draft_api_url = serializers.SerializerMethodField()
    request_part_api_url = serializers.SerializerMethodField()
    homepage_url = serializers.SerializerMethodField()
    songs_api_url = serializers.SerializerMethodField()
    signup_is_open = serializers.SerializerMethodField()

    class Meta:
        model = models.Show
        fields = [
            'pk',
            'name',
            'description',
            'published',
            'signup_is_open',
            'signup_deadline',
            'show_date',
            'show_time',
            'homepage_url',
            'api_url',
            'draft_api_url',
            'songs_api_url',
            'request_part_api_url',
            'songs',
        ]

    def get_signup_is_open(self, obj):
        today = date.today()
        return today <= obj.signup_deadline

    def get_api_url(self, obj):
        return reverse(
            'show_detail_api',
            kwargs={'slug': obj.instaband.slug, 'show_pk': obj.pk}
        )

    def get_draft_api_url(self, obj):
        return reverse(
            'show_draft_api',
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


class SongPartMicroSerializer(serializers.HyperlinkedModelSerializer):

    class Meta:
        model = models.SongPart

        fields = [
            'pk',
            'name',
            'api_url',
        ]


class MemberPartRequestMicroSerializer(serializers.HyperlinkedModelSerializer):
    part = SongPartMicroSerializer(read_only=True)
    song = SongMicroSerializer(read_only=True)

    class Meta:
        model = models.PartRequest

        fields = [
            'pk',
            'song',
            'part',
            'is_top_three',
        ]


class MemberPartMicroSerializer(serializers.HyperlinkedModelSerializer):
    song = SongMicroSerializer()
    is_top_three = serializers.SerializerMethodField()

    class Meta:
        model = models.SongPart

        fields = [
            'pk',
            'name',
            'is_top_three',
            'song',
        ]

    def get_is_top_three(self, obj):
        return models.PartRequest.objects.filter(
            song=obj.song,
            member=self.context['member'],
            is_top_three=True
        ).exists()


class ShowParticipantSerializer(serializers.HyperlinkedModelSerializer):
    first_name = serializers.CharField(source='user.first_name', read_only=True)
    last_name = serializers.CharField(source='user.last_name', read_only=True)
    parts = serializers.SerializerMethodField()
    requests = serializers.SerializerMethodField()

    class Meta:
        model = models.InstabandMember
        fields = [
            'pk',
            'first_name',
            'last_name',
            'parts',
            'requests',
        ]

    def get_parts(self, obj):
        parts = models.SongPart.objects.filter(
            song__show=self.context['show'],
            member=obj
        ).all()
        return MemberPartMicroSerializer(parts, context={'member': obj}, many=True).data

    def get_requests(self, obj):
        parts = models.SongPart.objects.filter(
            song__show=self.context['show'],
            member=obj
        ).all()
        requests = models.PartRequest.objects.filter(
            song__show=self.context['show'],
            member=obj
        ).exclude(song__in=[p.song for p in parts]).all()
        return MemberPartRequestMicroSerializer(requests, many=True).data
