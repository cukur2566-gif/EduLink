from django import forms

from .models import Course, Lesson


class CourseForm(forms.ModelForm):

    class Meta:
        model = Course

        fields = [
            'category',
            'title',
            'description',
            'level',
            'price',
            'image',
            'is_published',
        ]

        widgets = {
            'description': forms.Textarea(
                attrs={'rows': 5}
            ),
            'price': forms.NumberInput(
                attrs={'min': 0, 'step': '0.01'}
            ),
            'image': forms.ClearableFileInput(
                attrs={'accept': 'image/*'}
            ),
        }

    def clean_title(self):
        title = self.cleaned_data['title'].strip()

        if len(title) < 3:
            raise forms.ValidationError(
                'Course title must contain at least 3 characters.'
            )

        return title


class LessonForm(forms.ModelForm):

    class Meta:
        model = Lesson

        fields = [
            'title',
            'content',
            'video_url',
            'order',
        ]

        widgets = {
            'content': forms.Textarea(
                attrs={'rows': 6}
            ),
            'video_url': forms.URLInput(
                attrs={
                    'placeholder': 'https://example.com/video'
                }
            ),
            'order': forms.NumberInput(
                attrs={'min': 1}
            ),
        }

    def __init__(self, *args, course=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.course = course

    def clean_title(self):
        title = self.cleaned_data['title'].strip()

        if len(title) < 3:
            raise forms.ValidationError(
                'Lesson title must contain at least 3 characters.'
            )

        return title

    def clean_order(self):
        order = self.cleaned_data['order']

        if self.course is None:
            raise forms.ValidationError(
                'A course must be specified.'
            )

        lessons = Lesson.objects.filter(
            course=self.course,
            order=order
        )

        if self.instance.pk:
            lessons = lessons.exclude(
                pk=self.instance.pk
            )

        if lessons.exists():
            raise forms.ValidationError(
                'A lesson with this order already exists.'
            )

        return order