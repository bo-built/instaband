import secrets
import uuid
from datetime import datetime
from django.utils import timezone
from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils.text import slugify


class Instaband(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=200, unique=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or "instaband"
            slug = base_slug
            while Instaband.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{secrets.token_hex(3)}"
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def api_url(self):
        return reverse('insataband_detail_api', kwargs={'slug': self.slug})

    @property
    def shows_api_url(self):
        return reverse('show_api', kwargs={'slug': self.slug})

    @property
    def homepage_url(self):
        return reverse('instaband_detail', kwargs={'slug': self.slug})


class InstabandInvitationKey(models.Model):
    instaband = models.ForeignKey(
        Instaband,
        on_delete=models.CASCADE,
        related_name='invitations'
    )
    user_email = models.EmailField()
    token = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateField(null=True)


class InstabandMember(models.Model):
    instaband = models.ForeignKey(
        Instaband,
        on_delete=models.CASCADE,
        related_name='members'
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    is_admin = models.BooleanField(default=False)


class Show(models.Model):
    name = models.CharField(max_length=120)
    instaband = models.ForeignKey(
        Instaband,
        on_delete=models.CASCADE,
        related_name='shows',
    )
    signup_deadline = models.DateTimeField()
    show_time = models.DateTimeField()

    class meta:
        unique_together = ('name', 'instaband')

    @property
    def show_status(self):
        now = timezone.now()
        today = timezone.localdate()
        deadline = self.signup_deadline
        if isinstance(deadline, datetime):
            deadline = timezone.localdate(deadline) if timezone.is_aware(deadline) else deadline.date()  # noqa

        if deadline >= today:
            return 'open'

        if self.show_time >= now:
            return 'buffering'

        return 'closed'

    @property
    def homepage_url(self):
        return reverse(
            'instaband_show',
            kwargs={'slug': self.instaband.slug, 'show_pk': self.pk}
        )

    @property
    def api_url(self):
        return reverse(
            'show_detail_api',
            kwargs={'slug': self.instaband.slug, 'show_pk': self.pk}
        )

    @property
    def songs_api_url(self):
        return reverse(
            'song_api',
            kwargs={'slug': self.instaband.slug, 'show_pk': self.pk}
        )


class Song(models.Model):
    show = models.ForeignKey(
        Show,
        on_delete=models.CASCADE,
        related_name='songs',
    )
    artist = models.CharField(max_length=150)
    title = models.CharField(max_length=150)
    reference_link = models.URLField(blank=True, null=True)

    @property
    def new_part(self):
        return {}

    @property
    def api_url(self):
        return reverse(
            'song_detail_api',
            kwargs={
                'slug': self.show.instaband.slug,
                'show_pk': self.show.pk,
                'song_pk': self.pk
            }
        )

    @property
    def song_parts_api_url(self):
        return reverse(
            'song_part_api',
            kwargs={
                'slug': self.show.instaband.slug,
                'show_pk': self.show.pk,
                'song_pk': self.pk
            }
        )


class SongPart(models.Model):
    song = models.ForeignKey(Song, on_delete=models.CASCADE, related_name='parts')
    name = models.CharField(max_length=150)
    member = models.ForeignKey(
        InstabandMember,
        on_delete=models.CASCADE,
        related_name='parts',
        blank=True,
        null=True
    )

    class Meta:
        unique_together = ('song', 'name')

    @property
    def api_url(self):
        return reverse(
            'song_part_detail_api',
            kwargs={
                'slug': self.song.show.instaband.slug,
                'show_pk': self.song.show.pk,
                'song_pk': self.song.pk,
                'part_pk': self.pk
            }
        )

    @classmethod
    def top_three_request(self):
        if self.member:
            request = PartRequest.objects.filter(
                song=self.song,
                member=self.member
            ).first()
            if request:
                return request.is_top_three
        return False


class PartRequest(models.Model):
    song = models.ForeignKey(Song, on_delete=models.CASCADE, related_name='requests')
    part = models.ForeignKey(SongPart, on_delete=models.CASCADE, related_name='requests')
    member = models.ForeignKey(InstabandMember, on_delete=models.CASCADE, related_name='requests')
    is_top_three = models.BooleanField(default=False)

    class Meta:
        # members can only request one part per song for now
        unique_together = ('song', 'member')
