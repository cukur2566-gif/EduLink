from django.contrib import messages
from django.db.models import Count
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)
from django.views.decorators.http import require_http_methods

from accounts.decorators import approved_tutor_required

from .models import Course
from .forms import CourseForm


@approved_tutor_required
@require_http_methods(["GET"])
def tutor_course_list(request):

    courses = Course.objects.filter(
        tutor=request.user
    ).select_related(
        'category'
    ).annotate(
        lesson_count=Count('lessons')
    )

    return render(
        request,
        'courses/tutor/course_list.html',
        {'courses': courses}
    )


@approved_tutor_required
@require_http_methods(["GET", "POST"])
def tutor_course_create(request):

    if request.method == 'POST':

        form = CourseForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            course = form.save(commit=False)
            course.tutor = request.user
            course.save()

            messages.success(
                request,
                'Course created successfully.'
            )

            return redirect(
                'courses:tutor_course_list'
            )

    else:
        form = CourseForm()

    return render(
        request,
        'courses/tutor/course_form.html',
        {
            'form': form,
            'page_title': 'Create Course',
        }
    )


@approved_tutor_required
@require_http_methods(["GET", "POST"])
def tutor_course_update(request, pk):

    course = get_object_or_404(
        Course,
        pk=pk,
        tutor=request.user
    )

    if request.method == 'POST':

        form = CourseForm(
            request.POST,
            request.FILES,
            instance=course
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Course updated successfully.'
            )

            return redirect(
                'courses:tutor_course_list'
            )

    else:
        form = CourseForm(instance=course)

    return render(
        request,
        'courses/tutor/course_form.html',
        {
            'form': form,
            'course': course,
            'page_title': 'Edit Course',
        }
    )


@approved_tutor_required
@require_http_methods(["GET", "POST"])
def tutor_course_delete(request, pk):

    course = get_object_or_404(
        Course,
        pk=pk,
        tutor=request.user
    )

    if request.method == 'POST':

        if course.enrollments.exists():

            messages.error(
                request,
                'Cannot delete a course with enrolled students.'
            )

            return redirect(
                'courses:tutor_course_list'
            )

        course.delete()

        messages.success(
            request,
            'Course deleted successfully.'
        )

        return redirect(
            'courses:tutor_course_list'
        )

    return render(
        request,
        'courses/tutor/course_confirm_delete.html',
        {'course': course}
    )