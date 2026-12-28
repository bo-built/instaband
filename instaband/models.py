import secrets
from datetime import date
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


class InstabandInvitationKey(models.Model):
    instaband = models.ForeignKey(
        Instaband,
        on_delete=models.CASCADE,
        related_name='invitations'
    )
    user_email = models.EmailField()
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateField(null=True)

    class Meta:
        unique_together = ('instaband', 'user_email')


class InstabandMember(models.Model):
    instaband = models.ForeignKey(
        Instaband,
        on_delete=models.CASCADE,
        related_name='members'
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='instaband_memberships')
    is_admin = models.BooleanField(default=False)

    def __str__(self):
        return (
            f"InstabandMember {self.pk}: {self.user.first_name} "
            f"{self.user.last_name}: instaband {self.instaband.pk}"
        )


class Show(models.Model):
    name = models.CharField(max_length=120)
    instaband = models.ForeignKey(
        Instaband,
        on_delete=models.CASCADE,
        related_name='shows',
    )
    description = models.CharField(max_length=250, blank=True, null=True)
    signup_deadline = models.DateField(blank=True, null=True)
    show_date = models.DateField(blank=True, null=True)
    show_time = models.TimeField(blank=True, null=True)
    published = models.BooleanField(default=False)
    initial_assigment_lock = models.BooleanField(default=False)
    final_assigment_lock = models.BooleanField(default=False)

    class meta:
        unique_together = ('name', 'instaband')

    def __str__(self):
        return (
            f"Show {self.pk}: {self.name} "
        )

    @property
    def signup_is_open(self):
        return self.published and date.today() <= self.signup_deadline

    @property
    def participating_members(self):
        unique_participants = InstabandMember.objects.filter(
            requests__show=self
        ).distinct()
        participants = sorted(unique_participants, key=lambda participant: (
            participant.user.last_name,
            participant.user.first_name,
        ))
        return participants

    @property
    def unassigned_participants(self):
        participants = []
        for participant in self.participating_members:
            assigned_count = 0
            for song in self.songs.all():
                assigned_count += song.parts.filter(
                    participant=participant
                ).count()
            if assigned_count == 0:
                participants.append(participant)
        participants = sorted(participants, key=lambda participant: (
            participant.user.last_name,
            participant.user.first_name,
        ))
        return participants


class Song(models.Model):
    show = models.ForeignKey(
        Show,
        on_delete=models.CASCADE,
        related_name='songs',
    )
    artist = models.CharField(max_length=150)
    title = models.CharField(max_length=150)
    reference_link = models.URLField(blank=True, null=True)

    def __str__(self):
        return (
            f"Song {self.pk}: {self.title} "
        )


class SongPart(models.Model):
    song = models.ForeignKey(Song, on_delete=models.CASCADE, related_name='parts')
    name = models.CharField(max_length=150)
    participant = models.ForeignKey(
        InstabandMember,
        on_delete=models.CASCADE,
        related_name='parts',
        blank=True,
        null=True
    )
    is_locked = models.BooleanField(default=False)

    class Meta:
        unique_together = ('song', 'name')

    def __str__(self):
        return (
            f"SongPart {self.pk}: {self.name} for {self.song.title} "
        )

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
    show = models.ForeignKey(
        Show,
        on_delete=models.CASCADE,
        related_name='requests',
    )
    song = models.ForeignKey(Song, on_delete=models.CASCADE, related_name='requests')
    part = models.ForeignKey(SongPart, on_delete=models.CASCADE, related_name='requests')
    participant = models.ForeignKey(
        InstabandMember,
        on_delete=models.CASCADE,
        related_name='requests'
    )
    is_top_three = models.BooleanField(default=False)
    assigned = models.BooleanField(default=False, db_index=True)

    class Meta:
        # members can only request one part per song for now
        unique_together = ('song', 'participant')

    def __str__(self):
        return (
            f"SongRequest {self.pk}: from {self.participant.user.first_name} "
            f"for {self.part.name} on {self.song.title} "
        )
