from django.http import HttpResponse
from django.template import loader
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views import View
from django.core.exceptions import PermissionDenied

from usermanager.views import ProtectedView
from usermanager.forms import LoginForm
from instaband import forms, models


class InstabandProtectedView(ProtectedView):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        if kwargs.get('slug'):
            self.instaband = get_object_or_404(
                models.Instaband,
                slug=kwargs['slug']
            )
            self.instaband_member = get_object_or_404(
                models.InstabandMember,
                user=request.user,
                instaband=self.instaband
            )

            if kwargs.get('show_pk'):
                self.show = get_object_or_404(
                    self.instaband.shows,
                    pk=kwargs['show_pk']
                )

                if kwargs.get('song_pk'):
                    self.song = get_object_or_404(
                        self.show.songs,
                        pk=kwargs['song_pk']
                    )
        return super().dispatch(request, *args, **kwargs)


class Help(View):
    def get(self, request):
        template = loader.get_template('help.html')
        context = {}
        return HttpResponse(template.render(context, request))


class Home(View):
    def get(self, request):
        if not request.user.is_authenticated:
            template = loader.get_template('about.html')
            context = {
                'login_form': LoginForm(),
            }
            return HttpResponse(template.render(context, request))
        else:
            template = loader.get_template('instaband/home.html')
            invitations = models.InstabandInvitationKey.objects.filter(
                user_email__iexact=request.user.email
            )
            context = {
                'invitations': invitations,
                'new_instaband_form': forms.InstabandForm(x_model='new_instaband'),
            }
            return HttpResponse(template.render(context, request))


class InstabandDetail(InstabandProtectedView):
    def get(self, request, slug):
        template = loader.get_template('instaband/instaband.html')
        breadcrumbs = [
            {
                'link': reverse('home'),
                'name': 'ShuffleBands'
            },
            {
                'name': self.instaband.name,
                'link': reverse('instaband_detail', kwargs={
                    'slug': self.instaband.slug,
                })
            }
        ]
        context = {
            'instaband': self.instaband,
            'instaband_member': self.instaband_member,
            'show_form': forms.ShowForm(x_model="new_show"),
            'breadcrumbs': breadcrumbs,
        }
        return HttpResponse(template.render(context, request))


class InstabandAdmin(InstabandProtectedView):
    def get(self, request, slug):
        if not self.instaband_member.is_admin:
            raise PermissionDenied('Only admins allowed')
        template = loader.get_template('instaband/instaband_admin.html')
        breadcrumbs = [
            {
                'link': reverse('home'),
                'name': 'ShuffleBands'
            },
            {
                'name': self.instaband.name,
                'link': reverse('instaband_detail', kwargs={
                    'slug': self.instaband.slug,
                })
            },
            {
                'name': 'Admin',
                'link': reverse('instaband_admin', kwargs={
                    'slug': self.instaband.slug,
                })
            }
        ]
        context = {
            'instaband': self.instaband,
            'instaband_member': self.instaband_member,
            'invitation_form': forms.MemberInvitationForm(),
            'edit_instaband_form': forms.InstabandForm(x_model='instaband'),
            'breadcrumbs': breadcrumbs,
        }
        return HttpResponse(template.render(context, request))


class Show(InstabandProtectedView):
    def get(self, request, slug, show_pk):
        if (
            self.show.state < self.show.State.PUBLISHED and not
            self.instaband_member.is_admin
        ):
            raise PermissionDenied("This show isn't available yet")

        template = loader.get_template('instaband/show.html')
        breadcrumbs = [
            {
                'link': reverse('home'),
                'name': 'ShuffleBands'
            },
            {
                'name': self.instaband.name,
                'link': reverse('instaband_detail', kwargs={
                    'slug': self.instaband.slug,
                })
            },
            {
                'name': self.show.name,
                'link': reverse('instaband_show', kwargs={
                    'slug': self.instaband.slug,
                    'show_pk': self.show.pk,
                })
            }
        ]

        context = {
            'instaband': self.instaband,
            'instaband_member': self.instaband_member,
            'show': self.show,
            'breadcrumbs': breadcrumbs,
        }
        return HttpResponse(template.render(context, request))


class ShowAdminView(InstabandProtectedView):
    def get(self, request, slug, show_pk):
        if not self.instaband_member.is_admin:
            raise PermissionDenied('Only admins allowed')

        template = loader.get_template('instaband/show_admin.html')
        breadcrumbs = [
            {
                'link': reverse('home'),
                'name': 'ShuffleBands'
            },
            {
                'name': self.instaband.name,
                'link': reverse('instaband_detail', kwargs={
                    'slug': self.instaband.slug,
                })
            },
            {
                'name': self.show.name,
                'link': reverse('instaband_show', kwargs={
                    'slug': self.instaband.slug,
                    'show_pk': self.show.pk,
                })
            },
            {
                'name': 'Manage',
                'link': reverse('instaband_show_admin', kwargs={
                    'slug': self.instaband.slug,
                    'show_pk': self.show.pk,
                })
            }
        ]

        edit_form = forms.ShowForm(x_model='show')
        context = {
            'instaband': self.instaband,
            'instaband_member': self.instaband_member,
            'show': self.show,
            'edit_song_form': forms.SongForm(x_model="song"),
            'edit_part_form': forms.SongPartForm(x_model="part"),
            'new_song_form': forms.SongForm(x_model="new_song"),
            'new_part_form': forms.SongPartForm(x_model="song.new_part"),
            'breadcrumbs': breadcrumbs,
            'show_form': edit_form
        }
        return HttpResponse(template.render(context, request))


class ShowAdminAssignmentsView(InstabandProtectedView):
    def get(self, request, slug, show_pk):
        if not self.instaband_member.is_admin:
            raise PermissionDenied('Only admins allowed')

        template = loader.get_template('instaband/manage_assignments.html')
        breadcrumbs = [
            {
                'link': reverse('home'),
                'name': 'ShuffleBands'
            },
            {
                'name': self.instaband.name,
                'link': reverse('instaband_detail', kwargs={
                    'slug': self.instaband.slug,
                })
            },
            {
                'name': self.show.name,
                'link': reverse('instaband_show', kwargs={
                    'slug': self.instaband.slug,
                    'show_pk': self.show.pk,
                })
            },
            {
                'name': 'Manage',
                'link': reverse('instaband_show_admin', kwargs={
                    'slug': self.instaband.slug,
                    'show_pk': self.show.pk,
                })
            },
            {
                'name': 'Assignments',
                'link': reverse('instaband_show_assingments_admin', kwargs={
                    'slug': self.instaband.slug,
                    'show_pk': self.show.pk,
                })
            }
        ]

        context = {
            'instaband': self.instaband,
            'instaband_member': self.instaband_member,
            'show': self.show,
            'breadcrumbs': breadcrumbs,
        }
        return HttpResponse(template.render(context, request))
