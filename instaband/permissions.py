from rest_framework import permissions
from django.shortcuts import get_object_or_404
from .models import Instaband, InstabandMember


class IsInstabandMemberOrAdminWrite(permissions.BasePermission):
    message = "You do not have permission to perform this action."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        slug = view.kwargs.get("slug")
        if not slug:
            return False

        # Populate view.instaband and view.instaband_member right when DRF checks permissions
        view.instaband = get_object_or_404(Instaband, slug=slug)
        view.instaband_member = InstabandMember.objects.filter(
            instaband=view.instaband,
            user=request.user,
        ).first()

        if not view.instaband_member:
            return False

        if request.method in permissions.SAFE_METHODS:
            return True

        return bool(view.instaband_member.is_admin)


class InstabandAdminContextMixin:
    permission_classes = [permissions.IsAuthenticated, IsInstabandMemberOrAdminWrite]

    def initial(self, request, *args, **kwargs):
        self.instaband = None
        self.instaband_member = None
        self.show = None
        self.song = None
        self.part = None

        # DRF runs auth, content negotiation, and IsInstabandMemberOrAdminWrite here
        super().initial(request, *args, **kwargs)

        # Safe to run get_object_or_404 now—accepted_renderer is already set!
        if self.instaband and kwargs.get("show_pk"):
            self.show = get_object_or_404(self.instaband.shows, pk=kwargs["show_pk"])

            if kwargs.get("song_pk"):
                self.song = get_object_or_404(self.show.songs, pk=kwargs["song_pk"])

                if kwargs.get("part_pk"):
                    self.part = get_object_or_404(self.song.parts, pk=kwargs["part_pk"])


class IsInstabandMemberWrite(permissions.BasePermission):
    message = "You do not have permission to perform this action."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        slug = view.kwargs.get("slug")
        if not slug:
            return False

        # Populate view.instaband and view.instaband_member right when DRF checks permissions
        view.instaband = get_object_or_404(Instaband, slug=slug)
        view.instaband_member = InstabandMember.objects.filter(
            instaband=view.instaband,
            user=request.user,
        ).first()

        if not view.instaband_member:
            return False

        return True


class InstabandMemberContextMixin:
    permission_classes = [permissions.IsAuthenticated, IsInstabandMemberWrite]

    def initial(self, request, *args, **kwargs):
        self.instaband = None
        self.instaband_member = None
        self.show = None
        self.song = None
        self.part = None

        # DRF runs auth, content negotiation, and IsInstabandMemberOrAdminWrite here
        super().initial(request, *args, **kwargs)

        # Safe to run get_object_or_404 now—accepted_renderer is already set!
        if self.instaband and kwargs.get("show_pk"):
            self.show = get_object_or_404(self.instaband.shows, pk=kwargs["show_pk"])

            if kwargs.get("song_pk"):
                self.song = get_object_or_404(self.show.songs, pk=kwargs["song_pk"])

                if kwargs.get("part_pk"):
                    self.part = get_object_or_404(self.song.parts, pk=kwargs["part_pk"])
