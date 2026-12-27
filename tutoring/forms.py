
from django import forms

from .models import AvailabilitySlot, Booking


class AvailabilitySlotForm(forms.ModelForm):

    class Meta:
        model = AvailabilitySlot

        fields = [
            'date',
            'start_time',
            'end_time',
        ]

        widgets = {
            'date': forms.DateInput(
                format='%Y-%m-%d',
                attrs={
                    'type': 'date',
                    'class': 'form-control',
                }
            ),
            'start_time': forms.TimeInput(
                format='%H:%M',
                attrs={
                    'type': 'time',
                    'class': 'form-control',
                }
            ),
            'end_time': forms.TimeInput(
                format='%H:%M',
                attrs={
                    'type': 'time',
                    'class': 'form-control',
                }
            ),
        }

        labels = {
            'date': 'Session Date',
            'start_time': 'Start Time',
            'end_time': 'End Time',
        }

    def __init__(self, *args, tutor, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.tutor = tutor


class BookingForm(forms.ModelForm):

    class Meta:

        model = Booking

        fields = ['note']

        widgets = {
            'note': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 4,
                    'maxlength': 1000,
                    'placeholder': (
                        'Describe what you would like '
                        'to learn during this session...'
                    )
                }
            )
        }

        labels = {
            'note': 'Session Notes (Optional)'
        }

    def clean_note(self):

        note = self.cleaned_data.get('note', '').strip()

        if len(note) > 1000:

            raise forms.ValidationError(
                'Notes cannot exceed 1000 characters.'
            )

        return note

