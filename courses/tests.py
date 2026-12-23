
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse

from accounts.models import Profile
from courses.models import Category, Course, Enrollment


User = get_user_model()


class CourseCRUDTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name='Programming'
        )

        cls.tutor = User.objects.create_user(
            username='course_tutor',
            password='TestPass123!'
        )
        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True
        )

        cls.other_tutor = User.objects.create_user(
            username='other_tutor'
        )
        Profile.objects.create(
            user=cls.other_tutor,
            role=Profile.Role.TUTOR,
            is_approved=True
        )

        cls.unapproved_tutor = User.objects.create_user(
            username='unapproved_tutor'
        )
        Profile.objects.create(
            user=cls.unapproved_tutor,
            role=Profile.Role.TUTOR,
            is_approved=False
        )

        cls.student = User.objects.create_user(
            username='course_student'
        )
        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT
        )

        cls.course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Django Course',
            description='Learn Django.',
            level='beginner',
            price=Decimal('50.00'),
            is_published=True
        )

    def setUp(self):
        self.client.force_login(self.tutor)

        self.list_url = reverse(
            'courses:tutor_course_list'
        )
        self.create_url = reverse(
            'courses:tutor_course_create'
        )
        self.update_url = reverse(
            'courses:tutor_course_update',
            args=[self.course.pk]
        )
        self.delete_url = reverse(
            'courses:tutor_course_delete',
            args=[self.course.pk]
        )

        self.valid_data = {
            'category': self.category.pk,
            'title': 'Python Programming',
            'description': 'Learn Python programming.',
            'level': 'beginner',
            'price': '25.00',
            'is_published': 'on',
        }

    def test_tutor_course_list(self):
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.course.title)

    def test_create_course_page(self):
        response = self.client.get(self.create_url)

        self.assertEqual(response.status_code, 200)

    def test_create_course(self):
        response = self.client.post(
            self.create_url,
            self.valid_data
        )

        self.assertRedirects(response, self.list_url)

        course = Course.objects.get(
            title='Python Programming'
        )

        self.assertEqual(course.tutor, self.tutor)
        self.assertEqual(course.price, Decimal('25.00'))
        self.assertTrue(course.is_published)

    def test_update_course(self):
        data = self.valid_data.copy()
        data['title'] = 'Updated Django Course'
        data['price'] = '75.00'

        response = self.client.post(
            self.update_url,
            data
        )

        self.assertRedirects(response, self.list_url)

        self.course.refresh_from_db()

        self.assertEqual(
            self.course.title,
            'Updated Django Course'
        )
        self.assertEqual(
            self.course.price,
            Decimal('75.00')
        )
        self.assertEqual(self.course.tutor, self.tutor)

    def test_invalid_title(self):
        data = self.valid_data.copy()
        data['title'] = 'AB'

        response = self.client.post(
            self.create_url,
            data
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            'title',
            response.context['form'].errors
        )
        self.assertEqual(Course.objects.count(), 1)

    def test_negative_price(self):
        data = self.valid_data.copy()
        data['price'] = '-50'

        response = self.client.post(
            self.create_url,
            data
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            'price',
            response.context['form'].errors
        )
        self.assertEqual(Course.objects.count(), 1)

    def test_delete_confirmation_does_not_delete(self):
        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            Course.objects.filter(
                pk=self.course.pk
            ).exists()
        )

    def test_delete_course(self):
        response = self.client.post(self.delete_url)

        self.assertRedirects(response, self.list_url)
        self.assertFalse(
            Course.objects.filter(
                pk=self.course.pk
            ).exists()
        )

    def test_cannot_delete_course_with_enrollments(self):
        Enrollment.objects.create(
            student=self.student,
            course=self.course
        )

        response = self.client.post(self.delete_url)

        self.assertRedirects(response, self.list_url)
        self.assertTrue(
            Course.objects.filter(
                pk=self.course.pk
            ).exists()
        )
        self.assertEqual(
            Enrollment.objects.filter(
                course=self.course
            ).count(),
            1
        )

    def test_guest_cannot_manage_courses(self):
        self.client.logout()

        for url in [
            self.list_url,
            self.create_url,
            self.update_url,
            self.delete_url,
        ]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)

    def test_student_cannot_manage_courses(self):
        self.client.force_login(self.student)

        for url in [
            self.list_url,
            self.create_url,
            self.update_url,
            self.delete_url,
        ]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 403)

    def test_unapproved_tutor_cannot_manage_courses(self):
        self.client.force_login(self.unapproved_tutor)

        for url in [
            self.list_url,
            self.create_url,
            self.update_url,
            self.delete_url,
        ]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 403)

    def test_other_tutor_cannot_see_owned_course(self):
        self.client.force_login(self.other_tutor)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.course.title)

    def test_other_tutor_cannot_update_course(self):
        self.client.force_login(self.other_tutor)

        response = self.client.get(self.update_url)
        self.assertEqual(response.status_code, 404)

        response = self.client.post(
            self.update_url,
            self.valid_data
        )
        self.assertEqual(response.status_code, 404)

        self.course.refresh_from_db()
        self.assertEqual(self.course.title, 'Django Course')

    def test_other_tutor_cannot_delete_course(self):
        self.client.force_login(self.other_tutor)

        response = self.client.get(self.delete_url)
        self.assertEqual(response.status_code, 404)

        response = self.client.post(self.delete_url)
        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Course.objects.filter(
                pk=self.course.pk
            ).exists()
        )

    def test_course_owner_cannot_be_overridden(self):
        data = self.valid_data.copy()
        data['tutor'] = self.other_tutor.pk

        response = self.client.post(
            self.create_url,
            data
        )

        self.assertRedirects(response, self.list_url)

        course = Course.objects.get(
            title='Python Programming'
        )
        self.assertEqual(course.tutor, self.tutor)

    def test_create_course_requires_csrf(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.tutor)

        response = csrf_client.post(
            self.create_url,
            self.valid_data
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Course.objects.count(), 1)


from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import Profile
from courses.models import Category, Course, Lesson


class LessonCRUDTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()

        cls.tutor = User.objects.create_user(
            username='lesson_tutor'
        )
        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True
        )

        cls.other_tutor = User.objects.create_user(
            username='other_lesson_tutor'
        )
        Profile.objects.create(
            user=cls.other_tutor,
            role=Profile.Role.TUTOR,
            is_approved=True
        )

        cls.unapproved_tutor = User.objects.create_user(
            username='unapproved_lesson_tutor'
        )
        Profile.objects.create(
            user=cls.unapproved_tutor,
            role=Profile.Role.TUTOR,
            is_approved=False
        )

        cls.student = User.objects.create_user(
            username='lesson_student'
        )
        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT
        )

        cls.category = Category.objects.create(
            name='Lesson Testing'
        )

        cls.course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Django Course',
            description='Learn Django.',
            level='beginner',
            price=50,
            is_published=True
        )

        cls.other_course = Course.objects.create(
            tutor=cls.other_tutor,
            category=cls.category,
            title='Other Course',
            description='Another course.',
            level='beginner',
            price=25
        )

        cls.lesson = Lesson.objects.create(
            course=cls.course,
            title='Introduction to Django',
            content='Introduction content.',
            order=1
        )

    def setUp(self):
        self.client.force_login(self.tutor)

        self.list_url = reverse(
            'courses:tutor_lesson_list',
            args=[self.course.pk]
        )

        self.create_url = reverse(
            'courses:tutor_lesson_create',
            args=[self.course.pk]
        )

        self.update_url = reverse(
            'courses:tutor_lesson_update',
            args=[self.course.pk, self.lesson.pk]
        )

        self.delete_url = reverse(
            'courses:tutor_lesson_delete',
            args=[self.course.pk, self.lesson.pk]
        )

        self.valid_data = {
            'title': 'Django Models',
            'content': 'Learn Django models.',
            'video_url': '',
            'order': 2
        }

    def test_lesson_list(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.lesson.title)

    def test_create_lesson_page(self):
        response = self.client.get(self.create_url)
        self.assertEqual(response.status_code, 200)

    def test_create_lesson(self):
        response = self.client.post(
            self.create_url, self.valid_data
        )
        self.assertRedirects(response, self.list_url)

        self.assertTrue(
            Lesson.objects.filter(
                course=self.course,
                title='Django Models',
                order=2
            ).exists()
        )

    def test_update_lesson(self):
        data = {
            **self.valid_data,
            'title': 'Updated Django Lesson',
            'order': 1
        }

        response = self.client.post(
            self.update_url, data
        )

        self.assertRedirects(response, self.list_url)
        self.lesson.refresh_from_db()

        self.assertEqual(
            self.lesson.title,
            'Updated Django Lesson'
        )
        self.assertEqual(
            self.lesson.course_id,
            self.course.pk
        )

    def test_duplicate_order_rejected(self):
        data = {**self.valid_data, 'order': 1}

        response = self.client.post(
            self.create_url, data
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            'order', response.context['form'].errors
        )
        self.assertEqual(self.course.lessons.count(), 1)

    def test_short_title_rejected(self):
        data = {**self.valid_data, 'title': 'AB'}

        response = self.client.post(
            self.create_url, data
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            'title', response.context['form'].errors
        )
        self.assertEqual(self.course.lessons.count(), 1)

    def test_zero_order_rejected(self):
        data = {**self.valid_data, 'order': 0}

        response = self.client.post(
            self.create_url, data
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            'order', response.context['form'].errors
        )
        self.assertEqual(self.course.lessons.count(), 1)

    def test_invalid_video_url_rejected(self):
        data = {
            **self.valid_data,
            'video_url': 'invalid-url'
        }

        response = self.client.post(
            self.create_url, data
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            'video_url', response.context['form'].errors
        )
        self.assertEqual(self.course.lessons.count(), 1)

    def test_delete_get_does_not_delete(self):
        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            Lesson.objects.filter(pk=self.lesson.pk).exists()
        )

    def test_delete_lesson(self):
        response = self.client.post(self.delete_url)

        self.assertRedirects(response, self.list_url)
        self.assertFalse(
            Lesson.objects.filter(pk=self.lesson.pk).exists()
        )
        self.assertTrue(
            Course.objects.filter(pk=self.course.pk).exists()
        )

    def test_guest_access_denied(self):
        self.client.logout()

        for url in [
            self.list_url,
            self.create_url,
            self.update_url,
            self.delete_url
        ]:
            with self.subTest(url=url):
                self.assertEqual(
                    self.client.get(url).status_code, 302
                )

    def test_student_access_denied(self):
        self.client.force_login(self.student)

        for url in [
            self.list_url,
            self.create_url,
            self.update_url,
            self.delete_url
        ]:
            with self.subTest(url=url):
                self.assertEqual(
                    self.client.get(url).status_code, 403
                )

    def test_unapproved_tutor_access_denied(self):
        self.client.force_login(self.unapproved_tutor)

        for url in [
            self.list_url,
            self.create_url,
            self.update_url,
            self.delete_url
        ]:
            with self.subTest(url=url):
                self.assertEqual(
                    self.client.get(url).status_code, 403
                )

    def test_other_tutor_access_denied(self):
        self.client.force_login(self.other_tutor)

        for url in [
            self.list_url,
            self.create_url,
            self.update_url,
            self.delete_url
        ]:
            with self.subTest(url=url):
                self.assertEqual(
                    self.client.get(url).status_code, 404
                )

    def test_other_tutor_post_denied(self):
        self.client.force_login(self.other_tutor)

        for url in [
            self.create_url,
            self.update_url,
            self.delete_url
        ]:
            with self.subTest(url=url):
                response = self.client.post(
                    url, self.valid_data
                )
                self.assertEqual(response.status_code, 404)

        self.lesson.refresh_from_db()
        self.assertEqual(
            self.lesson.title, 'Introduction to Django'
        )
        self.assertEqual(self.course.lessons.count(), 1)

    def test_mismatched_course_and_lesson(self):
        self.client.force_login(self.other_tutor)

        for name in [
            'courses:tutor_lesson_update',
            'courses:tutor_lesson_delete'
        ]:
            url = reverse(
                name,
                args=[self.other_course.pk, self.lesson.pk]
            )

            with self.subTest(url=url):
                self.assertEqual(
                    self.client.get(url).status_code, 404
                )
                self.assertEqual(
                    self.client.post(
                        url, self.valid_data
                    ).status_code, 404
                )

        self.lesson.refresh_from_db()
        self.assertEqual(
            self.lesson.course_id, self.course.pk
        )
        self.assertEqual(
            self.lesson.title, 'Introduction to Django'
        )

    def test_forged_course_id_ignored(self):
        data = {
            **self.valid_data,
            'course': self.other_course.pk,
            'course_id': self.other_course.pk
        }

        response = self.client.post(
            self.create_url, data
        )

        self.assertRedirects(response, self.list_url)

        lesson = Lesson.objects.get(
            title='Django Models'
        )

        self.assertEqual(
            lesson.course_id, self.course.pk
        )
        self.assertEqual(
            self.other_course.lessons.count(), 0
        )

    def test_lesson_ordering(self):
        Lesson.objects.create(
            course=self.course,
            title='Third Lesson',
            content='Third content.',
            order=3
        )

        Lesson.objects.create(
            course=self.course,
            title='Second Lesson',
            content='Second content.',
            order=2
        )

        response = self.client.get(self.list_url)

        orders = [
            lesson.order
            for lesson in response.context['lessons']
        ]

        self.assertEqual(orders, [1, 2, 3])

    def test_csrf_protection(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.tutor)

        for url in [
            self.create_url,
            self.update_url,
            self.delete_url
        ]:
            with self.subTest(url=url):
                response = csrf_client.post(
                    url, self.valid_data
                )
                self.assertEqual(response.status_code, 403)

        self.assertEqual(self.course.lessons.count(), 1)
        self.assertTrue(
            Lesson.objects.filter(pk=self.lesson.pk).exists()
        )


class PublicCourseCatalogTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        from django.contrib.auth import get_user_model
        from accounts.models import Profile
        from courses.models import Category, Course, Lesson

        User = get_user_model()

        cls.category = Category.objects.create(
            name='Catalog Testing'
        )

        cls.tutor = User.objects.create_user(
            username='catalog_approved_tutor'
        )

        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True
        )

        cls.pending_tutor = User.objects.create_user(
            username='catalog_pending_tutor'
        )

        Profile.objects.create(
            user=cls.pending_tutor,
            role=Profile.Role.TUTOR,
            is_approved=False
        )

        cls.student = User.objects.create_user(
            username='catalog_student'
        )

        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT
        )

        cls.published_course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Public Django Course',
            description='Learn Django development.',
            level='beginner',
            price=50,
            is_published=True
        )

        cls.draft_course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Hidden Draft Course',
            description='Unpublished course.',
            level='beginner',
            price=20,
            is_published=False
        )

        cls.pending_course = Course.objects.create(
            tutor=cls.pending_tutor,
            category=cls.category,
            title='Unapproved Tutor Course',
            description='Course from an unapproved tutor.',
            level='beginner',
            price=30,
            is_published=True
        )

        Lesson.objects.create(
            course=cls.published_course,
            title='Introduction to Django',
            content='Django introduction.',
            order=1
        )

        Lesson.objects.create(
            course=cls.published_course,
            title='Django Models',
            content='Learning Django models.',
            order=2
        )

    def setUp(self):
        from django.urls import reverse

        self.url = reverse('courses:course_list')

    def test_guest_can_access_catalog(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            'courses/course_list.html'
        )

    def test_student_can_access_catalog(self):
        self.client.force_login(self.student)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_published_course_is_visible(self):
        response = self.client.get(self.url)
        self.assertContains(
            response,
            self.published_course.title
        )

    def test_draft_course_is_hidden(self):
        response = self.client.get(self.url)
        self.assertNotContains(
            response,
            self.draft_course.title
        )

    def test_unapproved_tutor_course_is_hidden(self):
        response = self.client.get(self.url)
        self.assertNotContains(
            response,
            self.pending_course.title
        )

    def test_only_eligible_courses_are_returned(self):
        response = self.client.get(self.url)
        courses = response.context['courses']

        self.assertEqual(len(courses), 1)
        self.assertEqual(
            courses[0].pk,
            self.published_course.pk
        )

    def test_course_lesson_count(self):
        response = self.client.get(self.url)
        course = response.context['courses'][0]

        self.assertEqual(course.lesson_count, 2)

    def test_course_becomes_visible_after_publication(self):
        self.draft_course.is_published = True
        self.draft_course.save(
            update_fields=['is_published']
        )

        response = self.client.get(self.url)
        self.assertContains(
            response,
            self.draft_course.title
        )

    def test_course_hidden_after_unpublishing(self):
        self.published_course.is_published = False
        self.published_course.save(
            update_fields=['is_published']
        )

        response = self.client.get(self.url)
        self.assertNotContains(
            response,
            self.published_course.title
        )

    def test_course_visible_after_tutor_approval(self):
        profile = self.pending_tutor.profile
        profile.is_approved = True
        profile.save(update_fields=['is_approved'])

        response = self.client.get(self.url)
        self.assertContains(
            response,
            self.pending_course.title
        )

    def test_course_hidden_after_approval_revoked(self):
        profile = self.tutor.profile
        profile.is_approved = False
        profile.save(update_fields=['is_approved'])

        response = self.client.get(self.url)
        self.assertNotContains(
            response,
            self.published_course.title
        )

    def test_empty_catalog_message(self):
        self.published_course.is_published = False
        self.published_course.save(
            update_fields=['is_published']
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'No Courses Available'
        )
        self.assertEqual(
            len(response.context['courses']),
            0
        )

    def test_home_redirects_to_catalog(self):
        response = self.client.get('/')
        self.assertRedirects(response, self.url)

    def test_catalog_rejects_post_requests(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 405)

    def test_navbar_catalog_link(self):
        response = self.client.get(self.url)
        self.assertContains(
            response,
            f'href="{self.url}"'
        )


class CourseDetailTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        from django.contrib.auth import get_user_model
        from accounts.models import Profile
        from courses.models import Category, Course, Lesson

        User = get_user_model()

        cls.category = Category.objects.create(
            name='Details Testing'
        )

        cls.tutor = User.objects.create_user(
            username='detail_tutor',
            first_name='Test',
            last_name='Tutor'
        )

        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True,
            specialization='Web Development',
            bio='Experienced Django tutor.'
        )

        cls.student = User.objects.create_user(
            username='detail_student'
        )

        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT
        )

        cls.course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Django Details Course',
            description='Complete Django development course.',
            level='intermediate',
            price=75,
            is_published=True
        )

        cls.lesson2 = Lesson.objects.create(
            course=cls.course,
            title='Django Models',
            content='Private lesson content number two.',
            video_url='https://example.com/private-video-2',
            order=2
        )

        cls.lesson1 = Lesson.objects.create(
            course=cls.course,
            title='Introduction to Django',
            content='Private lesson content number one.',
            video_url='https://example.com/private-video-1',
            order=1
        )

    def setUp(self):
        from django.urls import reverse

        self.url = reverse(
            'courses:course_detail',
            args=[self.course.pk]
        )

    def test_guest_can_access_course_details(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            'courses/course_detail.html'
        )

    def test_student_can_access_course_details(self):
        self.client.force_login(self.student)
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_tutor_can_access_course_details(self):
        self.client.force_login(self.tutor)
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_course_information_visible(self):
        response = self.client.get(self.url)

        self.assertContains(response, self.course.title)
        self.assertContains(response, self.course.description)
        self.assertContains(response, '75.00')
        self.assertContains(response, 'Intermediate')
        self.assertContains(response, self.category.name)

    def test_tutor_information_visible(self):
        response = self.client.get(self.url)

        self.assertContains(response, 'Test Tutor')
        self.assertContains(response, 'Web Development')
        self.assertContains(response, 'Experienced Django tutor.')
        self.assertContains(response, 'Approved Tutor')

    def test_lesson_titles_visible(self):
        response = self.client.get(self.url)

        self.assertContains(response, self.lesson1.title)
        self.assertContains(response, self.lesson2.title)

    def test_lesson_ordering(self):
        response = self.client.get(self.url)
        lessons = list(response.context['lessons'])

        self.assertEqual(
            [lesson['order'] for lesson in lessons],
            [1, 2]
        )

    def test_lesson_count(self):
        response = self.client.get(self.url)

        self.assertEqual(
            response.context['course'].lesson_count,
            2
        )

    def test_lesson_contents_hidden(self):
        response = self.client.get(self.url)

        self.assertNotContains(
            response,
            self.lesson1.content
        )
        self.assertNotContains(
            response,
            self.lesson2.content
        )

    def test_video_urls_hidden(self):
        response = self.client.get(self.url)

        self.assertNotContains(
            response,
            self.lesson1.video_url
        )
        self.assertNotContains(
            response,
            self.lesson2.video_url
        )

    def test_public_lesson_fields_only(self):
        response = self.client.get(self.url)
        lessons = list(response.context['lessons'])

        for lesson in lessons:
            self.assertEqual(
                set(lesson.keys()),
                {'id', 'title', 'order'}
            )

    def test_student_cannot_see_private_lesson_data(self):
        self.client.force_login(self.student)
        response = self.client.get(self.url)

        self.assertNotContains(response, self.lesson1.content)
        self.assertNotContains(response, self.lesson2.content)
        self.assertNotContains(response, self.lesson1.video_url)
        self.assertNotContains(response, self.lesson2.video_url)

    def test_missing_course_returns_404(self):
        from django.urls import reverse

        url = reverse(
            'courses:course_detail',
            args=[self.course.pk + 99999]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    def test_unpublished_course_returns_404(self):
        self.course.is_published = False
        self.course.save(update_fields=['is_published'])

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_unapproved_tutor_course_returns_404(self):
        profile = self.tutor.profile
        profile.is_approved = False
        profile.save(update_fields=['is_approved'])

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_guest_login_and_register_links(self):
        from django.urls import reverse

        response = self.client.get(self.url)

        self.assertContains(
            response,
            f'href="{reverse("accounts:login")}"'
        )

        self.assertContains(
            response,
            f'href="{reverse("accounts:register")}"'
        )

    def test_student_enrollment_placeholder_visible(self):
        self.client.force_login(self.student)
        response = self.client.get(self.url)

        self.assertContains(
            response,
            'Enrollment Coming Soon'
        )

    def test_tutor_enrollment_placeholder_hidden(self):
        self.client.force_login(self.tutor)
        response = self.client.get(self.url)

        self.assertNotContains(
            response,
            'Enrollment Coming Soon'
        )

    def test_catalog_contains_details_link(self):
        from django.urls import reverse

        response = self.client.get(
            reverse('courses:course_list')
        )

        self.assertContains(
            response,
            f'href="{self.url}"'
        )

    def test_course_details_rejects_post(self):
        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 405)
