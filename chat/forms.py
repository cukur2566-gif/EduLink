from django import forms

from .models import ChatMessage


class ChatMessageForm(forms.ModelForm):

    MAX_BODY_LENGTH = 2000

    class Meta:
        model = ChatMessage
        fields = ('body',)
        widgets = {
            'body': forms.Textarea(attrs={
                'rows': 3,
                'maxlength': 2000,
                'placeholder': 'Write a message...',
                'class': 'form-control',
            }),
        }

    def clean_body(self):
        body = self.cleaned_data.get('body', '').strip()

        if not body:
            raise forms.ValidationError('Message cannot be blank.')

        if len(body) > self.MAX_BODY_LENGTH:
            raise forms.ValidationError(
                'Message cannot exceed 2000 characters.'
            )

        return body
