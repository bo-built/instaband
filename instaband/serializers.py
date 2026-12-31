from django.urls import reverse
from rest_framework import serializers

from instaband.models import (
    Instaband,
    InstabandMember,
    Show,
    Song,
    SongPart,
    PartRequest,
    InstabandInvitationKey,
)

from instaband.utils import (
    fetch_upcoming_shows_for_user,
)


class InstabandInvitationSerializer(serializers.HyperlinkedModelSerializer):
    instaband_name = serializers.CharField(source='instaband.name', read_only=True)
    accept_api = serializers.SerializerMethodField()
    decline_api = serializers.SerializerMethodField()
    api_url = serializers.SerializerMethodField()

    class Meta:
        model = InstabandInvitationKey
        fields = [
            'user_email',
            'instaband_name',
            'api_url',
            'accept_api',
            'decline_api',
        ]

    def get_api_url(self, obj):
        return reverse(
            'instaband_invitation_api',
            kwargs={'slug': obj.instaband.slug, 'pk': obj.pk}
        )

    def get_accept_api(self, obj):
        return reverse('instaband_accept_invitation_api', kwargs={'pk': obj.pk})

    def get_decline_api(self, obj):
        return reverse('instaband_decline_invitation_api', kwargs={'pk': obj.pk})

    def validate(self, attrs):
        if self.instance is None:  # POST only
            instaband = self.context.get('instaband')
            user_email = attrs.get('user_email')

            if instaband and InstabandInvitationKey.objects.filter(
                instaband=instaband,
                user_email__iexact=user_email,
            ).exists():
                raise serializers.ValidationError({
                    'user_email': 'An invitation for this email already exists for this instaband.'
                })

            if instaband and InstabandMember.objects.filter(
                instaband=instaband,
                user__email__iexact=user_email,
            ).exists():
                raise serializers.ValidationError({
                    'user_email': 'This user is already in your instaband.'
                })

        return attrs


class ParticipantSerializer(serializers.HyperlinkedModelSerializer):
    email = serializers.EmailField(source='user.email', read_only=True)
    first_name = serializers.CharField(source='user.first_name', read_only=True)
    last_name = serializers.CharField(source='user.last_name', read_only=True)
    api_url = serializers.SerializerMethodField()

    class Meta:
        model = InstabandMember
        fields = [
            'pk',
            'email',
            'first_name',
            'last_name',
            'is_admin',
            'api_url',
        ]

    def get_api_url(self, obj):
        return reverse(
            'instaband_participant_api',
            kwargs={
                'slug': obj.instaband.slug,
                'participant_pk': obj.pk,
            }
        )


class InstabandSerializer(serializers.HyperlinkedModelSerializer):
    api_url = serializers.SerializerMethodField()
    membership = serializers.SerializerMethodField()
    homepage_url = serializers.SerializerMethodField()
    upcoming_shows_url = serializers.SerializerMethodField()

    class Meta:
        model = Instaband
        fields = [
            'pk',
            'name',
            'slug',
            'api_url',
            'upcoming_shows_url',
            'homepage_url',
            'membership',
        ]

    def get_api_url(self, obj):
        return reverse('instaband_detail_api', kwargs={'slug': obj.slug})

    def get_membership(self, obj):
        if self.context.get('membership'):
            return ParticipantSerializer(self.context['membership']).data
        if self.context.get('user'):
            return ParticipantSerializer(
                obj.members.filter(user=self.context.get('user')).first()
            ).data
        return None

    def get_homepage_url(self, obj):
        return reverse('instaband_detail', kwargs={'slug': obj.slug})

    def get_upcoming_shows_url(self, obj):
        return reverse('upcoming_shows_api', kwargs={'slug': obj.slug})


class ShowSerializer(serializers.HyperlinkedModelSerializer):
    homepage_url = serializers.SerializerMethodField()
    api_url = serializers.SerializerMethodField()
    advance_api_url = serializers.SerializerMethodField()
    retreat_api_url = serializers.SerializerMethodField()
    show_draft_api = serializers.SerializerMethodField()
    show_lock_api = serializers.SerializerMethodField()
    state_display = serializers.CharField(source='get_state_display', read_only=True)

    class Meta:
        model = Show
        fields = [
            'pk',
            'name',
            'description',
            'state',
            'state_display',
            'signup_deadline',
            'show_date',
            'show_time',
            'venue_name',
            'venue_address',
            'signup_is_open',
            'homepage_url',
            'api_url',
            'advance_api_url',
            'retreat_api_url',
            'show_draft_api',
            'show_lock_api',
        ]

    def get_homepage_url(self, obj):
        return reverse(
            'instaband_show',
            kwargs={'slug': obj.instaband.slug, 'show_pk': obj.pk}
        )

    def get_advance_api_url(self, obj):
        return reverse(
            'show_state_api',
            kwargs={'slug': obj.instaband.slug, 'show_pk': obj.pk, 'direction': 'forward'}
        )

    def get_retreat_api_url(self, obj):
        return reverse(
            'show_state_api',
            kwargs={'slug': obj.instaband.slug, 'show_pk': obj.pk, 'direction': 'backward'}
        )

    def get_api_url(self, obj):
        return reverse(
            'show_detail_api',
            kwargs={'slug': obj.instaband.slug, 'show_pk': obj.pk}
        )

    def get_show_draft_api(self, obj):
        return reverse(
            'show_draft_api',
            kwargs={'slug': obj.instaband.slug, 'show_pk': obj.pk}
        )

    def get_show_lock_api(self, obj):
        return reverse(
            'show_lock_api',
            kwargs={'slug': obj.instaband.slug, 'show_pk': obj.pk}
        )


class UpcomingShows(serializers.ListSerializer):
    child = ShowSerializer()

    def to_representation(self, obj):
        shows = fetch_upcoming_shows_for_user(
            instaband=obj,
            user=self.context['user'],
        )
        return super().to_representation(shows)


class SongRequestSerializer(serializers.HyperlinkedModelSerializer):
    participant = ParticipantSerializer()
    part_pk = serializers.IntegerField(source='part.pk', read_only=True)

    class Meta:
        model = PartRequest

        fields = [
            'pk',
            'participant',
            'part_pk',
            'is_top_three',
            'assigned',
        ]


class SongPartSerializer(serializers.HyperlinkedModelSerializer):
    api_url = serializers.SerializerMethodField()
    participant = ParticipantSerializer()
    requests = SongRequestSerializer(many=True)
    is_requested = serializers.SerializerMethodField()
    is_top_three = serializers.SerializerMethodField()
    request_part_api_url = serializers.SerializerMethodField()
    assign_part_api = serializers.SerializerMethodField()
    lock_part_api = serializers.SerializerMethodField()

    class Meta:
        model = SongPart

        fields = [
            'pk',
            'name',
            'api_url',
            'request_part_api_url',
            'assign_part_api',
            'lock_part_api',
            'participant',
            'is_locked',
            'is_requested',
            'is_top_three',
            'requests',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        include_requests = False
        if self.context.get('participant') and self.context['participant'].is_admin:
            include_requests = True

        if not include_requests:
            self.fields.pop('requests', None)

    def get_is_requested(self, obj):
        if self.context.get('participant'):
            return obj.requests.filter(
                participant=self.context['participant']
            ).exists()
        return None

    def get_is_top_three(self, obj):
        if self.context.get('participant'):
            return obj.requests.filter(
                participant=self.context['participant'],
                is_top_three=True
            ).exists()
        return None

    def get_request_part_api_url(self, obj):
        return reverse(
            'instaband_request_part_api',
            kwargs={
                'slug': obj.song.show.instaband.slug,
                'show_pk': obj.song.show.pk,
                'song_pk': obj.song.pk,
                'part_pk': obj.pk,
            }
        )

    def get_lock_part_api(self, obj):
        return reverse(
            'lock_part_api',
            kwargs={
                'slug': obj.song.show.instaband.slug,
                'show_pk': obj.song.show.pk,
                'part_pk': obj.pk,
            }
        )

    def get_api_url(self, obj):
        return reverse(
            'song_part_api',
            kwargs={
                'slug': obj.song.show.instaband.slug,
                'show_pk': obj.song.show.pk,
                'song_pk': obj.song.pk,
                'part_pk': obj.pk,
            }
        )

    def get_assign_part_api(self, obj):
        return reverse(
            'assign_part_api',
            kwargs={
                'slug': obj.song.show.instaband.slug,
                'show_pk': obj.song.show.pk,
                'part_pk': obj.pk,
            }
        )


class SongSerializer(serializers.HyperlinkedModelSerializer):
    parts = serializers.SerializerMethodField()
    api_url = serializers.SerializerMethodField()
    parts_api_url = serializers.SerializerMethodField()

    class Meta:
        model = Song

        fields = [
            'pk',
            'artist',
            'title',
            'reference_link',
            'api_url',
            'parts_api_url',
            'parts',
        ]

    def get_parts(self, obj):
        parts = obj.parts.all()
        return SongPartSerializer(
            parts,
            context=self.context,
            many=True,
            read_only=True
        ).data

    def get_api_url(self, obj):
        return reverse(
            'song_detail_api',
            kwargs={
                'slug': obj.show.instaband.slug,
                'show_pk': obj.show.pk,
                'song_pk': obj.pk
            }
        )

    def get_parts_api_url(self, obj):
        return reverse(
            'song_parts_api',
            kwargs={
                'slug': obj.show.instaband.slug,
                'show_pk': obj.show.pk,
                'song_pk': obj.pk
            }
        )
