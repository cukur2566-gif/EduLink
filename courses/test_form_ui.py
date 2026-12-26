
from django import forms
from django.test import SimpleTestCase
from django.template.loader import render_to_string


class SampleForm(forms.Form):

    title = forms.CharField(
        min_length=3,
        help_text='Enter a valid title.'
    )

    description = forms.CharField(
        required=False,
        widget=forms.Textarea
    )

    price = forms.DecimalField(
        min_value=0
    )

    is_published = forms.BooleanField(
        required=False
    )

    reference = forms.CharField(
        required=False,
        widget=forms.HiddenInput
    )

    def clean(self):
        cleaned_data = super().clean()

        if cleaned_data.get('title') == 'Forbidden':
            raise forms.ValidationError(
                'This title is not allowed.'
            )

        return cleaned_data


class ReusableFormUITests(SimpleTestCase):

    def render_form(self, form):
        return render_to_string(
            'components/form_fields.html',
            {'form': form}
        )

    def test_visible_fields_rendered(self):
        html = self.render_form(SampleForm())

        for name in [
            'title',
            'description',
            'price',
            'is_published'
        ]:
            with self.subTest(name=name):
                self.assertIn(f'name="{name}"', html)

    def test_field_label_rendered(self):
        html = self.render_form(SampleForm())

        self.assertIn('for="id_title"', html)
        self.assertIn('Title', html)

    def test_required_field_indicator(self):
        html = self.render_form(SampleForm())

        self.assertIn(
            '<span class="text-danger" aria-hidden="true">*</span>',
            html
        )

    def test_optional_fields_not_marked_required(self):
        html = self.render_form(SampleForm())

        # Only title and price are required.
        self.assertEqual(
            html.count('aria-hidden="true">*</span>'),
            2
        )

    def test_help_text_rendered(self):
        html = self.render_form(SampleForm())

        self.assertIn('Enter a valid title.', html)
        self.assertIn('id="id_title_helptext"', html)

    def test_hidden_field_rendered(self):
        html = self.render_form(SampleForm())

        self.assertIn('type="hidden"', html)
        self.assertIn('name="reference"', html)

    def test_checkbox_rendered(self):
        html = self.render_form(SampleForm())

        self.assertIn('type="checkbox"', html)
        self.assertIn('name="is_published"', html)

    def test_invalid_field_error_rendered(self):
        form = SampleForm(data={
            'title': 'AB',
            'price': '50'
        })

        self.assertFalse(form.is_valid())

        html = self.render_form(form)

        self.assertIn(
            'Ensure this value has at least 3 characters',
            html
        )

        self.assertIn('id="id_title_error"', html)

    def test_invalid_field_css_class(self):
        form = SampleForm(data={
            'title': 'AB',
            'price': '50'
        })

        self.assertFalse(form.is_valid())

        html = self.render_form(form)

        self.assertIn('field-invalid', html)

    def test_negative_price_error(self):
        form = SampleForm(data={
            'title': 'Django Course',
            'price': '-10'
        })

        self.assertFalse(form.is_valid())

        html = self.render_form(form)

        self.assertIn(
            'Ensure this value is greater than or equal to 0',
            html
        )

    def test_non_field_error_rendered(self):
        form = SampleForm(data={
            'title': 'Forbidden',
            'price': '50'
        })

        self.assertFalse(form.is_valid())

        html = self.render_form(form)

        self.assertIn('alert alert-danger', html)
        self.assertIn('This title is not allowed.', html)
        self.assertIn('role="alert"', html)

    def test_bound_values_preserved(self):
        form = SampleForm(data={
            'title': 'AB',
            'description': 'Learning Django',
            'price': '50'
        })

        self.assertFalse(form.is_valid())

        html = self.render_form(form)

        self.assertIn('value="AB"', html)
        self.assertIn('value="50"', html)
        self.assertIn('Learning Django', html)

    def test_valid_form_has_no_error_class(self):
        form = SampleForm(data={
            'title': 'Django Course',
            'price': '50'
        })

        self.assertTrue(form.is_valid())

        html = self.render_form(form)

        self.assertNotIn('field-invalid', html)
        self.assertNotIn('alert alert-danger', html)

    def test_user_input_is_escaped(self):
        form = SampleForm(data={
            'title': '<script>alert(1)</script>',
            'price': '50'
        })

        html = self.render_form(form)

        self.assertNotIn('<script>alert(1)</script>', html)
        self.assertIn('&lt;script&gt;', html)
