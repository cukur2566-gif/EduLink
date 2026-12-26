
from decimal import Decimal

from django.test import SimpleTestCase
from django.template import Context, Template

from courses.templatetags.course_filters import (
    course_price,
    progress_percent,
    level_badge,
)


class CoursePriceFilterTests(SimpleTestCase):

    def test_positive_price(self):
        self.assertEqual(course_price(75), '$75.00')

    def test_free_course(self):
        self.assertEqual(course_price(0), 'Free')

    def test_decimal_price(self):
        self.assertEqual(
            course_price(Decimal('19.95')),
            '$19.95'
        )

    def test_large_price(self):
        self.assertEqual(
            course_price(1250.50),
            '$1,250.50'
        )

    def test_negative_price(self):
        self.assertEqual(course_price(-10), 'N/A')

    def test_none_price(self):
        self.assertEqual(course_price(None), 'N/A')

    def test_invalid_price(self):
        self.assertEqual(course_price('invalid'), 'N/A')

    def test_non_finite_price(self):
        for value in ['NaN', 'Infinity', '-Infinity']:
            with self.subTest(value=value):
                self.assertEqual(course_price(value), 'N/A')


class ProgressPercentFilterTests(SimpleTestCase):

    def test_partial_progress(self):
        self.assertEqual(
            progress_percent(66.67),
            '66.67%'
        )

    def test_zero_progress(self):
        self.assertEqual(progress_percent(0), '0%')

    def test_complete_progress(self):
        self.assertEqual(progress_percent(100), '100%')

    def test_above_maximum(self):
        self.assertEqual(progress_percent(150), '100%')

    def test_below_minimum(self):
        self.assertEqual(progress_percent(-10), '0%')

    def test_remove_trailing_zeros(self):
        self.assertEqual(progress_percent(50.50), '50.5%')

    def test_invalid_progress(self):
        self.assertEqual(progress_percent('invalid'), '0%')

    def test_none_progress(self):
        self.assertEqual(progress_percent(None), '0%')

    def test_non_finite_progress(self):
        for value in ['NaN', 'Infinity', '-Infinity']:
            with self.subTest(value=value):
                self.assertEqual(
                    progress_percent(value),
                    '0%'
                )


class LevelBadgeFilterTests(SimpleTestCase):

    def test_beginner_level(self):
        self.assertEqual(level_badge('beginner'), 'success')

    def test_intermediate_level(self):
        self.assertEqual(
            level_badge('intermediate'),
            'primary'
        )

    def test_advanced_level(self):
        self.assertEqual(level_badge('advanced'), 'danger')

    def test_unknown_level(self):
        self.assertEqual(level_badge('unknown'), 'secondary')

    def test_uppercase_level(self):
        self.assertEqual(level_badge('BEGINNER'), 'success')

    def test_none_level(self):
        self.assertEqual(level_badge(None), 'secondary')


class TemplateFiltersIntegrationTests(SimpleTestCase):

    def test_price_filter_rendering(self):

        template = Template(
            '{% load course_filters %}'
            '{{ price|course_price }}'
        )

        result = template.render(
            Context({'price': Decimal('75.00')})
        )

        self.assertEqual(result, '$75.00')

    def test_progress_filter_rendering(self):

        template = Template(
            '{% load course_filters %}'
            '{{ progress|progress_percent }}'
        )

        result = template.render(
            Context({'progress': 66.67})
        )

        self.assertEqual(result, '66.67%')

    def test_level_badge_rendering(self):

        template = Template(
            '{% load course_filters %}'
            '<span class="badge bg-{{ level|level_badge }}">'
            'Intermediate</span>'
        )

        result = template.render(
            Context({'level': 'intermediate'})
        )

        self.assertEqual(
            result,
            '<span class="badge bg-primary">'
            'Intermediate</span>'
        )
