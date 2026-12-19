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
    instaband = models.ForeignKey(Instaband, on_delete=models.CASCADE)
    user_email = models.EmailField()
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateField(null=True)


class InstabandUser(models.Model):
    instaband = models.ForeignKey(Instaband, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    is_admin = models.BooleanField(default=False)


class Show(models.Model):
    name = models.CharField(max_length=120)
    instaband = models.ForeignKey(Instaband, on_delete=models.CASCADE)
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    class meta:
        unique_together = ('name', 'instaband')
