
from django.test import TestCase
from tutoring.forms import ReviewForm


class ReviewFormTests(TestCase):

    def test_form_fields(self):
        form = ReviewForm()

        self.assertEqual(
            list(form.fields),
            ["rating", "comment"]
        )

    def test_rating_is_required(self):
        form = ReviewForm(data={"comment": ""})

        self.assertFalse(form.is_valid())
        self.assertIn("rating", form.errors)

    def test_comment_is_optional(self):
        form = ReviewForm(data={"rating": 5})

        self.assertTrue(form.is_valid())

    def test_all_valid_ratings(self):
        for rating in range(1, 6):
            with self.subTest(rating=rating):
                form = ReviewForm(
                    data={"rating": rating}
                )

                self.assertTrue(form.is_valid())
                self.assertEqual(
                    form.cleaned_data["rating"],
                    rating
                )

    def test_rating_below_minimum(self):
        form = ReviewForm(data={"rating": 0})

        self.assertFalse(form.is_valid())
        self.assertIn("rating", form.errors)

    def test_rating_above_maximum(self):
        form = ReviewForm(data={"rating": 6})

        self.assertFalse(form.is_valid())
        self.assertIn("rating", form.errors)

    def test_negative_rating(self):
        form = ReviewForm(data={"rating": -1})

        self.assertFalse(form.is_valid())

    def test_decimal_rating(self):
        form = ReviewForm(data={"rating": 2.5})

        self.assertFalse(form.is_valid())

    def test_non_numeric_rating(self):
        form = ReviewForm(data={"rating": "abc"})

        self.assertFalse(form.is_valid())

    def test_valid_comment(self):
        form = ReviewForm(data={
            "rating": 5,
            "comment": "Excellent Django session."
        })

        self.assertTrue(form.is_valid())
        self.assertEqual(
            form.cleaned_data["comment"],
            "Excellent Django session."
        )

    def test_comment_is_trimmed(self):
        form = ReviewForm(data={
            "rating": 4,
            "comment": "  Very helpful session.  "
        })

        self.assertTrue(form.is_valid())
        self.assertEqual(
            form.cleaned_data["comment"],
            "Very helpful session."
        )

    def test_empty_comment(self):
        form = ReviewForm(data={
            "rating": 5,
            "comment": ""
        })

        self.assertTrue(form.is_valid())
        self.assertEqual(
            form.cleaned_data["comment"],
            ""
        )

    def test_whitespace_only_comment(self):
        form = ReviewForm(data={
            "rating": 5,
            "comment": "     "
        })

        self.assertTrue(form.is_valid())
        self.assertEqual(
            form.cleaned_data["comment"],
            ""
        )

    def test_comment_maximum_length(self):
        form = ReviewForm(data={
            "rating": 5,
            "comment": "a" * 1000
        })

        self.assertTrue(form.is_valid())

    def test_comment_exceeds_maximum_length(self):
        form = ReviewForm(data={
            "rating": 5,
            "comment": "a" * 1001
        })

        self.assertFalse(form.is_valid())
        self.assertIn("comment", form.errors)

    def test_forged_booking_field_is_ignored(self):
        form = ReviewForm(data={
            "rating": 5,
            "comment": "Valid review",
            "booking": 999,
            "student": 999,
            "created_at": "2026-01-01"
        })

        self.assertTrue(form.is_valid())
        self.assertNotIn("booking", form.cleaned_data)
        self.assertNotIn("student", form.cleaned_data)
        self.assertNotIn("created_at", form.cleaned_data)
