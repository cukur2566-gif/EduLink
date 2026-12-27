from .services import DashboardService
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST

from .models import Profile
from .forms import (
    RegisterForm,
    UserUpdateForm,
    ProfileUpdateForm,
    TutorProfileUpdateForm,
)


def register_view(request):

    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    if request.method == 'POST':

        form = RegisterForm(request.POST)

        if form.is_valid():

            user = form.save()

            login(request, user)

            if user.profile.is_tutor:
                messages.info(
                    request,
                    'Account created. Please wait for admin approval.'
                )
            else:
                messages.success(
                    request,
                    'Account created successfully.'
                )

            return redirect('accounts:dashboard')

    else:
        form = RegisterForm()

    return render(
        request,
        'accounts/register.html',
        {'form': form}
    )


def login_view(request):

    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    if request.method == 'POST':

        form = AuthenticationForm(
            request,
            data=request.POST
        )

        if form.is_valid():

            login(request, form.get_user())

            messages.success(
                request,
                'Logged in successfully.'
            )

            return redirect('accounts:dashboard')

    else:
        form = AuthenticationForm(request)

    return render(
        request,
        'accounts/login.html',
        {'form': form}
    )


@login_required
@require_POST
def logout_view(request):

    logout(request)

    messages.success(
        request,
        'Logged out successfully.'
    )

    return redirect('accounts:login')




@login_required
def dashboard_view(request):

    if request.user.is_superuser:
        return redirect('admin:index')

    profile = getattr(request.user, 'profile', None)

    if profile is None:
        raise PermissionDenied(
            'User profile is required.'
        )

    if profile.role == Profile.Role.STUDENT:

        statistics = DashboardService.student_statistics(
            request
        )

        return render(
            request,
            'accounts/student_dashboard.html',
            {
                'profile': profile,
                **statistics
            }
        )

    if profile.role == Profile.Role.TUTOR:

        context = {
            'profile': profile
        }

        if profile.is_approved:
            context.update(
                DashboardService.tutor_statistics(
                    request.user
                )
            )

        return render(
            request,
            'accounts/tutor_dashboard.html',
            context
        )

    raise PermissionDenied('Invalid user role.')


@login_required
def profile_view(request):

    profile = getattr(
        request.user, 'profile', None
    )

    if profile is None:
        raise PermissionDenied(
            'User profile is required.'
        )

    return render(
        request,
        'accounts/profile.html',
        {'profile': profile}
    )


@login_required
def profile_edit_view(request):

    profile = getattr(
        request.user, 'profile', None
    )

    if profile is None:
        raise PermissionDenied(
            'User profile is required.'
        )

    if profile.is_tutor:
        profile_form_class = TutorProfileUpdateForm
    else:
        profile_form_class = ProfileUpdateForm

    if request.method == 'POST':

        user_form = UserUpdateForm(
            request.POST,
            instance=request.user
        )

        profile_form = profile_form_class(
            request.POST,
            request.FILES,
            instance=profile
        )

        if user_form.is_valid() and profile_form.is_valid():

            with transaction.atomic():

                user_form.save()

                profile_form.save()

            messages.success(
                request,
                'Profile updated successfully.'
            )

            return redirect('accounts:profile')

    else:

        user_form = UserUpdateForm(
            instance=request.user
        )

        profile_form = profile_form_class(
            instance=profile
        )

    return render(
        request,
        'accounts/profile_edit.html',
        {
            'user_form': user_form,
            'profile_form': profile_form,
        }
    )