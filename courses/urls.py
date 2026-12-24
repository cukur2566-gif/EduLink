from django.urls import path

from . import views


app_name = 'courses'


urlpatterns = [
    # Tutor Course CRUD
    
   path('', views.course_list, name='course_list'),
   path('<int:pk>/', views.course_detail, name='course_detail'),
 
    path(
        'tutor/',
        views.tutor_course_list,
        name='tutor_course_list'
    ),
    path(
        'tutor/create/',
        views.tutor_course_create,
        name='tutor_course_create'
    ),
    path(
        'tutor/<int:pk>/edit/',
        views.tutor_course_update,
        name='tutor_course_update'
    ),
    path(
        'tutor/<int:pk>/delete/',
        views.tutor_course_delete,
        name='tutor_course_delete'
    ),

    # Tutor Lesson CRUD
    path(
        'tutor/<int:course_id>/lessons/',
        views.tutor_lesson_list,
        name='tutor_lesson_list'
    ),
    path(
        'tutor/<int:course_id>/lessons/create/',
        views.tutor_lesson_create,
        name='tutor_lesson_create'
    ),
    path(
        'tutor/<int:course_id>/lessons/<int:pk>/edit/',
        views.tutor_lesson_update,
        name='tutor_lesson_update'
    ),
    path(
        'tutor/<int:course_id>/lessons/<int:pk>/delete/',
        views.tutor_lesson_delete,
        name='tutor_lesson_delete'
    ),

    path(
    '<int:pk>/enroll/',
    views.enroll_course,
    name='enroll_course'
   ),

    path(
     'student/my-courses/',
      views.student_course_list,
      name='student_course_list'
    ),
    
    
    path(
        '<int:course_id>/lessons/<int:lesson_id>/',
        views.student_lesson_detail,
        name='student_lesson_detail'
    ),

    path(
        '<int:course_id>/lessons/<int:lesson_id>/completion/',
        views.student_lesson_completion,
        name='student_lesson_completion'
    ),


]
