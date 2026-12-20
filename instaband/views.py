from django.http import HttpResponse
from django.template import loader
from django.shortcuts import get_object_or_404
from django.views import View

from usermanager.views import ProtectedView
from usermanager.forms import LoginForm
from instaband import forms, models


class InstabandProtectedView(ProtectedView):
    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)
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


class Home(View):
    def get(self, request):
        if not request.user.is_authenticated:
            template = loader.get_template('home_unauthenticated.html')
            context = {
                'login_form': LoginForm(),
            }
            return HttpResponse(template.render(context, request))
        else:
            template = loader.get_template('home_authenticated.html')
            context = {
                'new_instaband_form': forms.InstabandForm(x_model='new_instaband'),
            }
            return HttpResponse(template.render(context, request))


class InstabandDetail(InstabandProtectedView):
    def get(self, request, slug):
        template = loader.get_template('instaband_detail.html')
        context = {
            'instaband': self.instaband,
            'new_show_form': forms.ShowForm(x_model="new_show"),
        }
        return HttpResponse(template.render(context, request))
