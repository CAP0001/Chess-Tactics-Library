from django import forms
from django.contrib.auth.models import User
from .models import UserProfile


class LoginForm(forms.Form):
    username = forms.CharField(max_length=100)
    password = forms.CharField(widget=forms.PasswordInput)


class UpdateProfileForm(forms.Form):
    username = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=False)
    description = forms.CharField(max_length=500, required=False)
    avatar = forms.ImageField(required=False)
    background = forms.ImageField(required=False)
    move_highlight_color = forms.CharField(max_length=7, required=False)
    completed_move_color = forms.CharField(max_length=7, required=False)
    closed = forms.BooleanField(required=False)
    lichess_account = forms.URLField(max_length=500, required=False)
    chesscom_account = forms.URLField(max_length=500, required=False)

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if self.user:
            self.fields['username'].initial = self.user.username
            self.fields['email'].initial = self.user.email

            profile, _ = UserProfile.objects.get_or_create(user=self.user)
            self.fields['description'].initial = profile.description
            self.fields['lichess_account'].initial = profile.lichess_account
            self.fields['chesscom_account'].initial = profile.chesscom_account
            self.fields['move_highlight_color'].initial = profile.move_highlight_color
            self.fields['completed_move_color'].initial = profile.completed_move_color
            self.fields['closed'].initial = profile.closed

    def save(self):
        if not self.user:
            return None

        self.user.username = self.cleaned_data['username']
        self.user.email = self.cleaned_data.get('email', '')
        self.user.save()

        profile, _ = UserProfile.objects.get_or_create(user=self.user)

        avatar = self.cleaned_data.get('avatar')
        if avatar:
            profile.avatar = avatar

        background = self.cleaned_data.get('background')
        if background:
            profile.background = background

        move_color = self.cleaned_data.get('move_highlight_color')
        if move_color:
            profile.move_highlight_color = move_color

        completed_color = self.cleaned_data.get('completed_move_color')
        if completed_color:
            profile.completed_move_color = completed_color

        profile.description = self.cleaned_data.get('description', '')
        profile.chesscom_account = self.cleaned_data.get('chesscom_account') or None
        profile.lichess_account = self.cleaned_data.get('lichess_account') or None
        profile.closed = bool(self.cleaned_data.get('closed', False))

        profile.save()
        return self.user