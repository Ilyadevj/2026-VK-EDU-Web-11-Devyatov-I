import re

from django import forms
from django.db import transaction

from core.forms import BootstrapForm

from .models import Answer, Question, Tag, VoteValue

TAG_PATTERN = re.compile(r"[\w.+#-]+")
MAX_ID = 2**63 - 1


class QuestionForm(BootstrapForm, forms.ModelForm):
    tag_names = forms.CharField(
        label="Теги", max_length=150, required=False, help_text="До трёх тегов через запятую.",
        widget=forms.TextInput(attrs={"placeholder": "django, python"}),
    )

    class Meta:
        model = Question
        fields = ("title", "text", "tag_names")
        widgets = {"text": forms.Textarea(attrs={"rows": 7})}
        help_texts = {
            "title": "Кратко опишите проблему. До 160 символов.",
            "text": "Укажите, что вы пробовали. До 10 000 символов.",
        }

    def clean_tag_names(self):
        tags = dict.fromkeys(part.strip().casefold() for part in self.cleaned_data["tag_names"].split(","))
        tags.pop("", None)
        if len(tags) > 3:
            raise forms.ValidationError("Укажите максимум три тега.")
        if any(len(tag) > 40 or tag in {".", ".."} or not TAG_PATTERN.fullmatch(tag) for tag in tags):
            raise forms.ValidationError("Тег может содержать до 40 букв, цифр или знаков _, -, ., +, #.")
        return sorted(tags)

    @transaction.atomic
    def save(self, *, author):
        question = super().save(commit=False)
        question.author = author
        question.save()
        question.tags.set(Tag.objects.get_or_create(name=tag)[0] for tag in self.cleaned_data["tag_names"])
        return question


class AnswerForm(BootstrapForm, forms.ModelForm):
    class Meta:
        model = Answer
        fields = ("text",)
        widgets = {"text": forms.Textarea(attrs={"rows": 5})}
        help_texts = {"text": "До 10 000 символов."}

    def save(self, *, author, question):
        answer = super().save(commit=False)
        answer.author = author
        answer.question = question
        answer.save()
        return answer


class VoteForm(forms.Form):
    id = forms.IntegerField(min_value=1, max_value=MAX_ID)
    value = forms.TypedChoiceField(choices=VoteValue.choices, coerce=int)


class CorrectAnswerForm(forms.Form):
    question_id = forms.IntegerField(min_value=1, max_value=MAX_ID)
    answer_id = forms.IntegerField(min_value=1, max_value=MAX_ID)
