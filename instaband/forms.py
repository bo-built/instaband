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
            'placeholder': 'Enter a name for your ShuffleBand!',
        })
    )


class ShowForm(XModelForm):
    name = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter a name for your Show!',
        })
    )
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 4,
            'placeholder': '(Optional) Describe your show - theme / genre / etc..',
        })
    )
    venue_name = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Name of the place...',
        })
    )
    venue_address = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Address of the place...',
        })
    )
    signup_deadline = forms.DateField(
        widget=forms.DateInput(
            attrs={'type': 'date'}
        ),
    )
    show_date = forms.DateField(
        label='Date',
        widget=forms.DateInput(
            attrs={'type': 'date'}
        ),
    )
    show_time = forms.TimeField(
        label='Time',
        widget=forms.TimeInput(
            attrs={'type': 'time'}
        ),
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
            'placeholder': 'Enter part name ... ',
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
