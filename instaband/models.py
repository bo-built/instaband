import secrets
import uuid
from django.db import models
from django.contrib.auth.models import User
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
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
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
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    signup_expiration = models.DateField(blank=True, null=True)
    signup_status = models.CharField(
        max_length=6,
        choices=[
            ('open', 'open'),
            ('closed', 'closed'),
        ],
        default='open'
    )

    class meta:
        unique_together = ('name', 'instaband')


class Song(models.Model):
    show = models.ForeignKey(
        Show,
        on_delete=models.CASCADE,
        related_name='songs',
    )
    artist = models.CharField(max_length=150)
    title = models.CharField(max_length=150)
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    reference_link = models.URLField(blank=True, null=True)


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
