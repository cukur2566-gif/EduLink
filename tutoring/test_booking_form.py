
from django.test import SimpleTestCase

from tutoring.forms import BookingForm


class BookingFormTests(SimpleTestCase):

    def test_form_contains_only_note_field(self):
        form = BookingForm()

        self.assertEqual(
            list(form.fields),
            ["note"],
        )

    def test_note_is_optional(self):
        form = BookingForm()

        self.assertFalse(
            form.fields["note"].required
        )

    def test_empty_form_is_valid(self):
        form = BookingForm(data={})

        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["note"], "")

    def test_empty_note_is_valid(self):
        form = BookingForm(data={"note": ""})

        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["note"], "")

    def test_valid_note(self):
        note = "I want to learn Django ORM."

        form = BookingForm(data={"note": note})

        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["note"], note)

    def test_note_whitespace_is_trimmed(self):
        form = BookingForm(
            data={"note": "   Learn Django   "}
        )

        self.assertTrue(form.is_valid())

        self.assertEqual(
            form.cleaned_data["note"],
            "Learn Django",
        )

    def test_whitespace_only_note(self):
        form = BookingForm(data={"note": "    "})

        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["note"], "")

    def test_note_with_1000_characters_is_valid(self):
        form = BookingForm(
            data={"note": "a" * 1000}
        )

        self.assertTrue(form.is_valid())

        self.assertEqual(
            len(form.cleaned_data["note"]),
            1000,
        )

    def test_note_with_1001_characters_is_invalid(self):
        form = BookingForm(
            data={"note": "a" * 1001}
        )

        self.assertFalse(form.is_valid())
        self.assertIn("note", form.errors)

    def test_status_cannot_be_submitted(self):
        form = BookingForm(
            data={
                "note": "Test booking",
                "status": "confirmed",
            }
        )

        self.assertTrue(form.is_valid())
        self.assertNotIn("status", form.cleaned_data)

    def test_student_cannot_be_submitted(self):
        form = BookingForm(
            data={
                "note": "Test booking",
                "student": 999,
            }
        )

        self.assertTrue(form.is_valid())
        self.assertNotIn("student", form.cleaned_data)

    def test_slot_cannot_be_submitted(self):
        form = BookingForm(
            data={
                "note": "Test booking",
                "slot": 999,
            }
        )

        self.assertTrue(form.is_valid())
        self.assertNotIn("slot", form.cleaned_data)
