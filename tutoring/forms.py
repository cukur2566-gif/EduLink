
from django import forms

from .models import AvailabilitySlot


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
