
from datetime import time, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from courses.models import Category, Course, Enrollment
from tutoring.models import AvailabilitySlot, Booking, Review


class DashboardViewTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            username="student",
            first_name="Ahmed"
        )

        Profile.objects.create(
            user=cls.student,
            role="student"
        )

        cls.other_student = User.objects.create_user(
            username="other_student"
        )

        Profile.objects.create(
            user=cls.other_student,
            role="student"
        )

        cls.tutor = User.objects.create_user(
            username="tutor",
            first_name="Mohammed"
        )

        Profile.objects.create(
            user=cls.tutor,
            role="tutor",
            is_approved=True
        )

        cls.other_tutor = User.objects.create_user(
            username="other_tutor"
        )

        Profile.objects.create(
            user=cls.other_tutor,
            role="tutor",
            is_approved=True
        )

        cls.unapproved_tutor = User.objects.create_user(
            username="unapproved_tutor"
        )

        Profile.objects.create(
            user=cls.unapproved_tutor,
            role="tutor",
            is_approved=False
        )

        cls.admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="TestAdmin123!"
        )

        cls.no_profile_user = User.objects.create_user(
            username="no_profile"
        )

        cls.category = Category.objects.create(
            name="Programming"
        )

        cls.course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title="Django Course",
            description="Learn Django",
            price=Decimal("50.00"),
            is_published=True
        )

        Enrollment.objects.create(
            student=cls.student,
            course=cls.course
        )

        future_date = (
            timezone.localdate() + timedelta(days=7)
        )

        past_date = (
            timezone.localdate() - timedelta(days=7)
        )

        cls.available_slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=future_date,
            start_time=time(10, 0),
            end_time=time(11, 0)
        )

        pending_slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=future_date,
            start_time=time(12, 0),
            end_time=time(13, 0)
        )

        Booking.objects.create(
            student=cls.student,
            slot=pending_slot,
            status=Booking.Status.PENDING
        )

        completed_slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=past_date,
            start_time=time(10, 0),
            end_time=time(11, 0)
        )

        cls.completed_booking = Booking.objects.create(
            student=cls.student,
            slot=completed_slot,
            status=Booking.Status.DONE
        )

        Review.objects.create(
            booking=cls.completed_booking,
            rating=5
        )

    def setUp(self):

        self.url = reverse("accounts:dashboard")

    def get_dashboard(self, user):

        self.client.force_login(user)

        return self.client.get(self.url)

    # Access and Permissions

    def test_guest_redirected_to_login(self):

        response = self.client.get(self.url)

        self.assertRedirects(
            response,
            reverse("accounts:login") + "?next=" + self.url
        )

    def test_admin_redirected_to_admin(self):

        response = self.get_dashboard(self.admin)

        self.assertRedirects(
            response,
            reverse("admin:index")
        )

    def test_user_without_profile_forbidden(self):

        response = self.get_dashboard(
            self.no_profile_user
        )

        self.assertEqual(response.status_code, 403)

    # Student Dashboard

    def test_student_dashboard_status(self):

        response = self.get_dashboard(self.student)

        self.assertEqual(response.status_code, 200)

    def test_student_dashboard_template(self):

        response = self.get_dashboard(self.student)

        self.assertTemplateUsed(
            response,
            "accounts/student_dashboard.html"
        )

    def test_student_name_visible(self):

        response = self.get_dashboard(self.student)

        self.assertContains(response, "Welcome, Ahmed")

    def test_student_enrollment_statistics(self):

        response = self.get_dashboard(self.student)

        self.assertEqual(
            response.context["enrolled_courses_count"], 1
        )

    def test_student_booking_statistics(self):

        response = self.get_dashboard(self.student)

        self.assertEqual(
            response.context["total_bookings_count"], 2
        )

        self.assertEqual(
            response.context["pending_bookings_count"], 1
        )

        self.assertEqual(
            response.context["completed_sessions_count"], 1
        )

        self.assertEqual(
            response.context["confirmed_bookings_count"], 0
        )

        self.assertEqual(
            response.context["cancelled_bookings_count"], 0
        )

    def test_student_review_statistics(self):

        response = self.get_dashboard(self.student)

        self.assertEqual(
            response.context["submitted_reviews_count"], 1
        )

        self.assertEqual(
            response.context["reviewable_bookings_count"], 0
        )

    def test_student_favorites_statistics(self):

        self.client.force_login(self.student)

        session = self.client.session

        session["favorite_courses"] = [
            self.course.pk
        ]

        session.save()

        response = self.client.get(self.url)

        self.assertEqual(
            response.context["favorites_count"], 1
        )

    def test_student_empty_dashboard(self):

        response = self.get_dashboard(
            self.other_student
        )

        self.assertEqual(
            response.context["enrolled_courses_count"], 0
        )

        self.assertEqual(
            response.context["total_bookings_count"], 0
        )

        self.assertEqual(
            response.context["submitted_reviews_count"], 0
        )

    def test_student_tutor_management_hidden(self):

        response = self.get_dashboard(self.student)

        self.assertNotContains(
            response, "Manage Availability"
        )

        self.assertNotContains(
            response, "Manage Courses"
        )

    def test_student_navigation_links(self):

        response = self.get_dashboard(self.student)

        for name in [
            "courses:student_course_list",
            "courses:favorite_list",
            "tutoring:student_booking_list",
            "courses:course_list",
            "tutoring:tutor_list",
            "accounts:profile_edit"
        ]:

            self.assertContains(
                response,
                reverse(name)
            )

    def test_student_booking_filter_links(self):

        response = self.get_dashboard(self.student)

        url = reverse(
            "tutoring:student_booking_list"
        )

        for status in Booking.Status.values:

            self.assertContains(
                response,
                f"{url}?status={status}"
            )

    def test_student_no_review_required_message(self):

        response = self.get_dashboard(self.student)

        self.assertContains(
            response,
            "No sessions awaiting review."
        )

    def test_student_review_required_message(self):

        Review.objects.filter(
            booking=self.completed_booking
        ).delete()

        response = self.get_dashboard(self.student)

        self.assertEqual(
            response.context["reviewable_bookings_count"], 1
        )

        self.assertContains(
            response,
            "Review Sessions"
        )

    # Approved Tutor Dashboard

    def test_tutor_dashboard_status(self):

        response = self.get_dashboard(self.tutor)

        self.assertEqual(response.status_code, 200)

    def test_tutor_dashboard_template(self):

        response = self.get_dashboard(self.tutor)

        self.assertTemplateUsed(
            response,
            "accounts/tutor_dashboard.html"
        )

    def test_tutor_name_visible(self):

        response = self.get_dashboard(self.tutor)

        self.assertContains(
            response,
            "Welcome, Mohammed"
        )

    def test_tutor_approval_message(self):

        response = self.get_dashboard(self.tutor)

        self.assertContains(
            response,
            "Your tutor account is approved."
        )

    def test_tutor_course_statistics(self):

        response = self.get_dashboard(self.tutor)

        self.assertEqual(
            response.context["total_courses_count"], 1
        )

        self.assertEqual(
            response.context["published_courses_count"], 1
        )

        self.assertEqual(
            response.context["draft_courses_count"], 0
        )

    def test_tutor_enrollment_statistics(self):

        response = self.get_dashboard(self.tutor)

        self.assertEqual(
            response.context["total_enrollments_count"], 1
        )

        self.assertEqual(
            response.context["unique_students_count"], 1
        )

    def test_tutor_availability_statistics(self):

        response = self.get_dashboard(self.tutor)

        self.assertEqual(
            response.context["available_slots_count"], 1
        )

    def test_tutor_booking_statistics(self):

        response = self.get_dashboard(self.tutor)

        self.assertEqual(
            response.context["total_bookings_count"], 2
        )

        self.assertEqual(
            response.context["pending_bookings_count"], 1
        )

        self.assertEqual(
            response.context["completed_sessions_count"], 1
        )

    def test_tutor_rating_statistics(self):

        response = self.get_dashboard(self.tutor)

        self.assertEqual(
            response.context["average_rating"], 5.0
        )

        self.assertEqual(
            response.context["reviews_count"], 1
        )

    def test_tutor_empty_dashboard(self):

        response = self.get_dashboard(
            self.other_tutor
        )

        self.assertEqual(
            response.context["total_courses_count"], 0
        )

        self.assertEqual(
            response.context["total_bookings_count"], 0
        )

        self.assertEqual(
            response.context["available_slots_count"], 0
        )

        self.assertIsNone(
            response.context["average_rating"]
        )

    def test_tutor_not_rated_message(self):

        response = self.get_dashboard(
            self.other_tutor
        )

        self.assertContains(
            response,
            "Not Rated Yet"
        )

    def test_tutor_management_links(self):

        response = self.get_dashboard(self.tutor)

        for name in [
            "courses:tutor_course_list",
            "courses:tutor_course_create",
            "tutoring:tutor_availability_list",
            "tutoring:tutor_availability_create",
            "tutoring:tutor_booking_list",
            "accounts:profile_edit"
        ]:

            self.assertContains(
                response,
                reverse(name)
            )

    def test_tutor_public_profile_link(self):

        response = self.get_dashboard(self.tutor)

        self.assertContains(
            response,
            reverse(
                "tutoring:tutor_detail",
                kwargs={"pk": self.tutor.pk}
            )
        )

    def test_tutor_booking_filter_links(self):

        response = self.get_dashboard(self.tutor)

        url = reverse(
            "tutoring:tutor_booking_list"
        )

        for status in Booking.Status.values:

            self.assertContains(
                response,
                f"{url}?status={status}"
            )

    # Unapproved Tutor Dashboard

    def test_unapproved_tutor_dashboard_status(self):

        response = self.get_dashboard(
            self.unapproved_tutor
        )

        self.assertEqual(response.status_code, 200)

    def test_unapproved_tutor_approval_warning(self):

        response = self.get_dashboard(
            self.unapproved_tutor
        )

        self.assertContains(
            response,
            "Awaiting Approval"
        )

    def test_unapproved_tutor_management_hidden(self):

        response = self.get_dashboard(
            self.unapproved_tutor
        )

        self.assertNotContains(
            response, "Manage Courses"
        )

        self.assertNotContains(
            response, "Manage Availability"
        )

        self.assertNotContains(
            response, "Manage Bookings"
        )

    def test_unapproved_tutor_statistics_hidden(self):

        response = self.get_dashboard(
            self.unapproved_tutor
        )

        self.assertNotContains(
            response, "Course Statistics"
        )

        self.assertNotContains(
            response, "Booking Overview"
        )

        self.assertIsNone(
            response.context.get("total_courses_count")
        )

    def test_unapproved_tutor_profile_link(self):

        response = self.get_dashboard(
            self.unapproved_tutor
        )

        self.assertContains(
            response,
            "Complete Profile"
        )

        self.assertContains(
            response,
            reverse("accounts:profile_edit")
        )
