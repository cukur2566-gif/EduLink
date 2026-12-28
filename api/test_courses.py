
from django.contrib.auth.models import User
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Profile
from courses.models import Category, Course, Lesson


class PublicCourseAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.tutor = User.objects.create_user(
            username='api_tutor',
            first_name='Approved',
            last_name='Tutor',
            email='private@example.com'
        )

        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True,
            phone='0591234567'
        )

        cls.unapproved_tutor = User.objects.create_user(
            username='api_unapproved'
        )

        Profile.objects.create(
            user=cls.unapproved_tutor,
            role=Profile.Role.TUTOR,
            is_approved=False
        )

        cls.student = User.objects.create_user(
            username='api_student'
        )

        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT
        )

        cls.category = Category.objects.create(
            name='API Web Development'
        )

        cls.course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Published Django Course',
            description='Learn Django REST Framework.',
            level='intermediate',
            price=75,
            is_published=True
        )

        cls.draft_course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Draft Course',
            description='Private draft.',
            price=50,
            is_published=False
        )

        cls.hidden_course = Course.objects.create(
            tutor=cls.unapproved_tutor,
            category=cls.category,
            title='Unapproved Tutor Course',
            description='Hidden course.',
            price=50,
            is_published=True
        )

        cls.lesson1 = Lesson.objects.create(
            course=cls.course,
            title='Introduction',
            content='Private lesson content.',
            video_url='https://example.com/private-video',
            order=1
        )

        cls.lesson2 = Lesson.objects.create(
            course=cls.course,
            title='Django Models',
            content='Private models content.',
            order=2
        )

        cls.list_url = reverse('api:course_list')

    def detail_url(self, course):

        return reverse(
            'api:course_detail',
            kwargs={'pk': course.pk}
        )

    # ======================================
    # Public Access
    # ======================================

    def test_guest_can_list_courses(self):

        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_guest_can_view_course_detail(self):

        response = self.client.get(
            self.detail_url(self.course)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_student_can_list_courses(self):

        self.client.force_authenticate(
            user=self.student
        )

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)

    def test_tutor_can_list_courses(self):

        self.client.force_authenticate(
            user=self.tutor
        )

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)

    # ======================================
    # Course Visibility
    # ======================================

    def test_published_course_is_visible(self):

        response = self.client.get(self.list_url)

        ids = [item['id'] for item in response.data]

        self.assertIn(self.course.pk, ids)

    def test_draft_course_is_hidden(self):

        response = self.client.get(self.list_url)

        ids = [item['id'] for item in response.data]

        self.assertNotIn(self.draft_course.pk, ids)

    def test_unapproved_tutor_course_is_hidden(self):

        response = self.client.get(self.list_url)

        ids = [item['id'] for item in response.data]

        self.assertNotIn(self.hidden_course.pk, ids)

    def test_draft_course_detail_returns_404(self):

        response = self.client.get(
            self.detail_url(self.draft_course)
        )

        self.assertEqual(response.status_code, 404)

    def test_unapproved_course_detail_returns_404(self):

        response = self.client.get(
            self.detail_url(self.hidden_course)
        )

        self.assertEqual(response.status_code, 404)

    def test_nonexistent_course_returns_404(self):

        response = self.client.get(
            reverse(
                'api:course_detail',
                kwargs={'pk': 99999999}
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_course_hidden_after_tutor_unapproval(self):

        profile = self.tutor.profile

        profile.is_approved = False

        profile.save(
            update_fields=['is_approved']
        )

        response = self.client.get(
            self.detail_url(self.course)
        )

        self.assertEqual(response.status_code, 404)

    def test_empty_course_list(self):

        Course.objects.update(
            is_published=False
        )

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data, [])

    # ======================================
    # Serialization
    # ======================================

    def test_course_title(self):

        response = self.client.get(
            self.detail_url(self.course)
        )

        self.assertEqual(
            response.data['title'],
            self.course.title
        )

    def test_category_serialization(self):

        response = self.client.get(
            self.detail_url(self.course)
        )

        self.assertEqual(
            response.data['category']['id'],
            self.category.pk
        )

        self.assertEqual(
            response.data['category']['name'],
            self.category.name
        )

    def test_tutor_serialization(self):

        response = self.client.get(
            self.detail_url(self.course)
        )

        self.assertEqual(
            response.data['tutor_id'],
            self.tutor.pk
        )

        self.assertEqual(
            response.data['tutor_name'],
            'Approved Tutor'
        )

    def test_tutor_name_fallback(self):

        self.tutor.first_name = ''
        self.tutor.last_name = ''

        self.tutor.save(
            update_fields=[
                'first_name',
                'last_name'
            ]
        )

        response = self.client.get(
            self.detail_url(self.course)
        )

        self.assertEqual(
            response.data['tutor_name'],
            self.tutor.username
        )

    def test_course_price(self):

        response = self.client.get(
            self.detail_url(self.course)
        )

        self.assertEqual(
            response.data['price'],
            '75.00'
        )

    def test_lesson_count_in_list(self):

        response = self.client.get(self.list_url)

        self.assertEqual(
            response.data[0]['lesson_count'],
            2
        )

    def test_lesson_count_in_detail(self):

        response = self.client.get(
            self.detail_url(self.course)
        )

        self.assertEqual(
            response.data['lesson_count'],
            2
        )

    def test_course_without_lessons(self):

        self.course.lessons.all().delete()

        response = self.client.get(
            self.detail_url(self.course)
        )

        self.assertEqual(
            response.data['lesson_count'],
            0
        )

        self.assertEqual(
            response.data['lessons'],
            []
        )

    def test_lesson_order(self):

        response = self.client.get(
            self.detail_url(self.course)
        )

        orders = [
            lesson['order']
            for lesson in response.data['lessons']
        ]

        self.assertEqual(orders, [1, 2])

    # ======================================
    # Privacy
    # ======================================

    def test_course_list_excludes_lessons(self):

        response = self.client.get(self.list_url)

        self.assertNotIn(
            'lessons',
            response.data[0]
        )

    def test_lesson_content_is_private(self):

        response = self.client.get(
            self.detail_url(self.course)
        )

        for lesson in response.data['lessons']:

            self.assertNotIn('content', lesson)

    def test_lesson_video_url_is_private(self):

        response = self.client.get(
            self.detail_url(self.course)
        )

        for lesson in response.data['lessons']:

            self.assertNotIn('video_url', lesson)

    def test_tutor_private_information_hidden(self):

        response = self.client.get(
            self.detail_url(self.course)
        )

        self.assertNotContains(
            response,
            'private@example.com'
        )

        self.assertNotContains(
            response,
            '0591234567'
        )

    # ======================================
    # HTTP Methods
    # ======================================

    def test_course_list_post_not_allowed(self):

        response = self.client.post(
            self.list_url,
            {},
            format='json'
        )

        self.assertEqual(response.status_code, 405)

    def test_course_detail_put_not_allowed(self):

        response = self.client.put(
            self.detail_url(self.course),
            {},
            format='json'
        )

        self.assertEqual(response.status_code, 405)

    def test_course_detail_patch_not_allowed(self):

        response = self.client.patch(
            self.detail_url(self.course),
            {},
            format='json'
        )

        self.assertEqual(response.status_code, 405)

    def test_course_detail_delete_not_allowed(self):

        response = self.client.delete(
            self.detail_url(self.course)
        )

        self.assertEqual(response.status_code, 405)

    def test_json_response(self):

        response = self.client.get(
            self.list_url,
            HTTP_ACCEPT='application/json'
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response['Content-Type'],
            'application/json'
        )
