from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from .models import Profile


User = get_user_model()


class RegisterForm(UserCreationForm):

    first_name = forms.CharField(max_length=150)

    last_name = forms.CharField(max_length=150)

    email = forms.EmailField(required=True)

    role = forms.ChoiceField(
        choices=Profile.Role.choices
    )

    class Meta:
        model = User

        fields = (
            'username',
            'first_name',
            'last_name',
            'email',
            'role',
            'password1',
            'password2',
        )

    def clean_email(self):
        email = self.cleaned_data['email'].lower()

        if User.objects.filter(
            email__iexact=email
        ).exists():
            raise forms.ValidationError(
                'This email is already registered.'
            )

        return email

    @transaction.atomic
    def save(self, commit=True):

        user = super().save(commit=False)

        user.email = self.cleaned_data['email']

        if commit:
            user.save()

            Profile.objects.create(
                user=user,
                role=self.cleaned_data['role'],
                is_approved=False,
            )

        return user


class UserUpdateForm(forms.ModelForm):

    email = forms.EmailField(required=True)

    class Meta:
        model = User

        fields = (
            'first_name',
            'last_name',
            'email',
        )

    def clean_email(self):
        email = self.cleaned_data['email'].lower()

        exists = User.objects.filter(
            email__iexact=email
        ).exclude(pk=self.instance.pk).exists()

        if exists:
            raise forms.ValidationError(
                'This email is already registered.'
            )

        return email


class ProfileUpdateForm(forms.ModelForm):

    class Meta:
        model = Profile

        fields = (
            'bio',
            'phone',
            'image',
        )


class TutorProfileUpdateForm(ProfileUpdateForm):

    class Meta(ProfileUpdateForm.Meta):

        fields = (
            'bio',
            'phone',
            'image',
            'specialization',
            'hourly_rate',
        )