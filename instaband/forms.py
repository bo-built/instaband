from django.utils import timezone
from django import forms


class XModelForm(forms.Form):
    def __init__(self, x_model, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.x_model = x_model
        for key, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'
            field.widget.attrs['autocomplete'] = 'off'
            self.fields[key].widget.attrs['x-model'] = f'{self.x_model}.{key}'


class InstabandForm(XModelForm):
    name = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter a name for your Instaband!',
        })
    )


def default_show_time():
    now = timezone.localtime()
    target = now.replace(hour=15, minute=30, second=0, microsecond=0)
    if target <= now:
        target += timezone.timedelta(days=1)
    return target


class ShowForm(XModelForm):
    name = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter a name for your Show!',
        })
    )
    signup_deadline = forms.DateField(
        help_text='(The last day folks can submit their song role requests)',
        initial=default_show_time,
        widget=forms.DateTimeInput(
            attrs={
                'type': 'datetime-local',
                'step': '900',
                'min': '2026-12-21T00:00',
                'x-init': 'new_show.signup_deadline = $el.value',
            },
            format='%Y-%m-%dT%H:%M',
        ),
    )
    show_time = forms.DateTimeField(
        initial=default_show_time,
        widget=forms.DateTimeInput(
            attrs={
                'type': 'datetime-local',
                'step': '900',
                'min': '2020-01-01T00:00',
                'x-init': 'new_show.show_time = $el.value',
            },
            format='%Y-%m-%dT%H:%M',
        ),
        input_formats=['%Y-%m-%dT%H:%M'],
    )


class SongForm(XModelForm):
    artist = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Who is the song by?',
        })
    )
    title = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'What is the title of the song?',
        })
    )
    reference_link = forms.URLField(
        help_text='Link to a specific version of the song people should reference',
        required=False,
        widget=forms.URLInput(attrs={
            'placeholder': 'https://....',
        })
    )


class SongPartForm(XModelForm):
    name = forms.CharField(
        required=True,
        label='Add Part',
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter a name for your Instaband!',
        })
    )


class MemberInvitationForm(forms.Form):
    user_email = forms.CharField(
        required=True,
        label='Send an Invitation',
        widget=forms.TextInput(attrs={
            'placeholder': 'Email address of someone to invite to your instaband',
            'x-model': 'invitation_email',
            'class': 'form-control',
        })
    )
