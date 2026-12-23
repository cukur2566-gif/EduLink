from django.core.exceptions import ValidationError
from django.views.decorators.http import require_POST


from accounts.decorators import student_required
from .models import Enrollment
from .services import EnrollmentService

from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)
from django.views.decorators.http import require_http_methods

from accounts.decorators import approved_tutor_required

from .models import Category, Course, Lesson

from .forms import CourseForm, LessonForm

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

    if request.method == 'POST':

        try:
            with transaction.atomic():

                course = get_object_or_404(
                    Course.objects.select_for_update(),
                    pk=pk,
                    tutor=request.user
                )

                has_enrollments = (
                    Enrollment.objects
                    .select_for_update()
                    .filter(course_id=course.pk)
                    .exists()
                )

                if has_enrollments:

                    messages.error(
                        request,
                        'Cannot delete a course with enrolled students.'
                    )

                    return redirect(
                        'courses:tutor_course_list'
                    )

                course.delete()

        except IntegrityError as error:

            if error.args and error.args[0] == 1451:

                messages.error(
                    request,
                    'Cannot delete a course with enrolled students.'
                )

                return redirect(
                    'courses:tutor_course_list'
                )

            raise

        messages.success(
            request,
            'Course deleted successfully.'
        )

        return redirect('courses:tutor_course_list')

    course = get_object_or_404(
        Course,
        pk=pk,
        tutor=request.user
    )

    return render(
        request,
        'courses/tutor/course_confirm_delete.html',
        {'course': course}
    )



# ==========================================
# Tutor Lesson CRUD
# ==========================================


@approved_tutor_required
@require_http_methods(["GET"])
def tutor_lesson_list(request, course_id):
    course = get_object_or_404(
        Course,
        pk=course_id,
        tutor=request.user
    )

    lessons = course.lessons.all().order_by('order', 'id')

    return render(
        request,
        'courses/tutor/lesson_list.html',
        {
            'course': course,
            'lessons': lessons,
        }
    )


@approved_tutor_required
@require_http_methods(["GET", "POST"])
def tutor_lesson_create(request, course_id):
    course = get_object_or_404(
        Course,
        pk=course_id,
        tutor=request.user
    )

    if request.method == 'POST':
        form = LessonForm(request.POST, course=course)

        if form.is_valid():
            try:
                with transaction.atomic():
                    lesson = form.save(commit=False)
                    lesson.course = course
                    lesson.save()

            except IntegrityError:
                form.add_error(
                    'order',
                    'Unable to save lesson. Check the lesson order.'
                )

            else:
                messages.success(
                    request,
                    'Lesson created successfully.'
                )

                return redirect(
                    'courses:tutor_lesson_list',
                    course_id=course.pk
                )

    else:
        form = LessonForm(course=course)

    return render(
        request,
        'courses/tutor/lesson_form.html',
        {
            'course': course,
            'form': form,
            'page_title': 'Create Lesson',
        }
    )


@approved_tutor_required
@require_http_methods(["GET", "POST"])
def tutor_lesson_update(request, course_id, pk):
    course = get_object_or_404(
        Course,
        pk=course_id,
        tutor=request.user
    )

    lesson = get_object_or_404(
        Lesson,
        pk=pk,
        course=course
    )

    if request.method == 'POST':
        form = LessonForm(
            request.POST,
            instance=lesson,
            course=course
        )

        if form.is_valid():
            try:
                with transaction.atomic():
                    form.save()

            except IntegrityError:
                form.add_error(
                    'order',
                    'Unable to save lesson. Check the lesson order.'
                )

            else:
                messages.success(
                    request,
                    'Lesson updated successfully.'
                )

                return redirect(
                    'courses:tutor_lesson_list',
                    course_id=course.pk
                )

    else:
        form = LessonForm(
            instance=lesson,
            course=course
        )

    return render(
        request,
        'courses/tutor/lesson_form.html',
        {
            'course': course,
            'lesson': lesson,
            'form': form,
            'page_title': 'Edit Lesson',
        }
    )


@approved_tutor_required
@require_http_methods(["GET", "POST"])
def tutor_lesson_delete(request, course_id, pk):
    course = get_object_or_404(
        Course,
        pk=course_id,
        tutor=request.user
    )

    lesson = get_object_or_404(
        Lesson,
        pk=pk,
        course=course
    )

    if request.method == 'POST':
        lesson.delete()

        messages.success(
            request,
            'Lesson deleted successfully.'
        )

        return redirect(
            'courses:tutor_lesson_list',
            course_id=course.pk
        )

    return render(
        request,
        'courses/tutor/lesson_confirm_delete.html',
        {
            'course': course,
            'lesson': lesson,
        }
    )



# Public Course Catalog
@require_http_methods(["GET"])
def course_list(request):
    courses = (
        Course.objects.filter(
            is_published=True,
            tutor__profile__role='tutor',
            tutor__profile__is_approved=True
        )
        .select_related(
            'category',
            'tutor',
            'tutor__profile'
        )
        .annotate(
            lesson_count=Count('lessons')
        )
        .order_by('-created_at', '-id')
    )

    # Search
    search_query = request.GET.get('q', '').strip()

    if search_query:
        courses = courses.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(tutor__first_name__icontains=search_query) |
            Q(tutor__last_name__icontains=search_query) |
            Q(tutor__username__icontains=search_query)
        )

    # Category Filtering
    categories = Category.objects.all().order_by('name')

    selected_category = request.GET.get(
        'category', ''
    ).strip()

    if selected_category:
        if selected_category in {
            str(category.pk) for category in categories
        }:
            courses = courses.filter(
                category_id=int(selected_category)
            )
        else:
            courses = courses.none()

    # Level Filtering
    levels = Course.Level.choices

    selected_level = request.GET.get(
        'level', ''
    ).strip()

    if selected_level:
        if selected_level in Course.Level.values:
            courses = courses.filter(
                level=selected_level
            )
        else:
            courses = courses.none()

    # Pagination
    paginator = Paginator(courses, 6)

    page_number = request.GET.get('page', 1)

    page_obj = paginator.get_page(page_number)

    # Preserve search and filter parameters
    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'courses/course_list.html',
        {
            'courses': page_obj.object_list,
            'page_obj': page_obj,
            'total_courses': paginator.count,
            'search_query': search_query,
            'categories': categories,
            'selected_category': selected_category,
            'levels': levels,
            'selected_level': selected_level,
            'query_params': query_params.urlencode()
        }
    )


# Public Course Details

@require_http_methods(["GET"])
def course_detail(request, pk):

    courses = (
        Course.objects
        .filter(
            is_published=True,
            tutor__profile__role='tutor',
            tutor__profile__is_approved=True
        )
        .select_related(
            'category',
            'tutor',
            'tutor__profile'
        )
        .annotate(lesson_count=Count('lessons'))
    )

    course = get_object_or_404(courses, pk=pk)

    lessons = (
        course.lessons
        .order_by('order', 'id')
        .values('id', 'title', 'order')
    )

    enrollment = None
    is_student = False

    if request.user.is_authenticated:
        profile = getattr(request.user, 'profile', None)

        if profile and profile.role == 'student':
            is_student = True

            enrollment = Enrollment.objects.filter(
                student=request.user,
                course=course
            ).first()

    return render(
        request,
        'courses/course_detail.html',
        {
            'course': course,
            'lessons': lessons,
            'is_student': is_student,
            'enrollment': enrollment
        }
    )

@student_required
@require_POST
def enroll_course(request, pk):
    try:
        EnrollmentService.enroll(
            student=request.user,
            course_id=pk
        )
    except ValidationError as error:
        messages.warning(request, error.message)
    else:
        messages.success(
            request,
            'You have successfully enrolled in this course.'
        )

    return redirect('courses:course_detail', pk=pk)


@student_required
@require_http_methods(["GET"])
def student_course_list(request):

    enrollments = (
        Enrollment.objects
        .filter(student=request.user)
        .select_related(
            'course',
            'course__category',
            'course__tutor',
            'course__tutor__profile'
        )
        .order_by('-enrolled_at', '-id')
    )

    return render(
        request,
        'courses/student/course_list.html',
        {'enrollments': enrollments}
    )