from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.db import transaction

from catalog.models import DocumentRequirement, DocumentType
from records.models import ReleaseRecord

User = get_user_model()


INPUT = "form-control w-full !rounded-md"
SELECT = "form-control w-full !rounded-md"
TEXTAREA = "form-control w-full !rounded-md"


class OfficeLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={"class": f"{INPUT} form-control-lg", "placeholder": "username"}),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": f"{INPUT} form-control-lg", "placeholder": "password"}),
    )


class DocumentTypeForm(forms.ModelForm):
    class Meta:
        model = DocumentType
        fields = ["code", "name", "description", "guidelines", "processing_days", "is_active"]
        widgets = {
            "code": forms.TextInput(attrs={"class": INPUT}),
            "name": forms.TextInput(attrs={"class": INPUT}),
            "description": forms.Textarea(attrs={"class": TEXTAREA, "rows": 3}),
            "guidelines": forms.Textarea(attrs={"class": TEXTAREA, "rows": 4}),
            "processing_days": forms.NumberInput(attrs={"class": INPUT, "min": 1}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class DocumentRequirementForm(forms.ModelForm):
    class Meta:
        model = DocumentRequirement
        fields = [
            "document_type",
            "name",
            "description",
            "is_mandatory",
            "allowed_extensions",
            "max_file_size_mb",
            "display_order",
        ]
        widgets = {
            "document_type": forms.Select(attrs={"class": SELECT}),
            "name": forms.TextInput(attrs={"class": INPUT}),
            "description": forms.Textarea(attrs={"class": TEXTAREA, "rows": 3}),
            "is_mandatory": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "allowed_extensions": forms.TextInput(attrs={"class": INPUT}),
            "max_file_size_mb": forms.NumberInput(attrs={"class": INPUT, "min": 1}),
            "display_order": forms.NumberInput(attrs={"class": INPUT, "min": 1}),
        }


class StaffCreateForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={"class": INPUT}))
    employee_id = forms.CharField(max_length=30, widget=forms.TextInput(attrs={"class": INPUT}))
    contact_number = forms.CharField(required=False, widget=forms.TextInput(attrs={"class": INPUT}))

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email"]
        widgets = {
            "username": forms.TextInput(attrs={"class": INPUT}),
            "first_name": forms.TextInput(attrs={"class": INPUT}),
            "last_name": forms.TextInput(attrs={"class": INPUT}),
            "email": forms.EmailInput(attrs={"class": INPUT}),
        }

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.STAFF
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
            profile = user.profile
            profile.employee_id = self.cleaned_data["employee_id"]
            profile.contact_number = self.cleaned_data.get("contact_number", "")
            profile.save()
        return user


class ReviewForm(forms.Form):
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": TEXTAREA, "rows": 3, "placeholder": "Review notes"}),
    )


class RejectForm(forms.Form):
    notes = forms.CharField(
        widget=forms.Textarea(attrs={"class": TEXTAREA, "rows": 3, "placeholder": "Rejection reason"}),
    )


class AssignForm(forms.Form):
    staff = forms.ModelChoiceField(
        queryset=User.objects.filter(role__in=[User.Role.STAFF, User.Role.ADMIN], is_active=True),
        widget=forms.Select(attrs={"class": SELECT}),
    )
    notes = forms.CharField(required=False, widget=forms.TextInput(attrs={"class": INPUT}))


class ReleaseForm(forms.Form):
    recipient_name = forms.CharField(widget=forms.TextInput(attrs={"class": INPUT}))
    delivery_method = forms.ChoiceField(
        choices=ReleaseRecord.DeliveryMethod.choices,
        widget=forms.Select(attrs={"class": SELECT}),
    )
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={"class": TEXTAREA, "rows": 2}))


class SettingsForm(forms.Form):
    first_name = forms.CharField(widget=forms.TextInput(attrs={"class": INPUT}))
    last_name = forms.CharField(widget=forms.TextInput(attrs={"class": INPUT}))
    email = forms.EmailField(required=False, widget=forms.EmailInput(attrs={"class": INPUT}))
    contact_number = forms.CharField(required=False, widget=forms.TextInput(attrs={"class": INPUT}))


class OfficePasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = INPUT
