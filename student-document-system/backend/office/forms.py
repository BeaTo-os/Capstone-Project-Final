from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from catalog.models import DocumentRequirement, DocumentType
from records.models import ReleaseRecord

from accounts.models import Profile

User = get_user_model()


INPUT = "form-control w-full !rounded-md"
SELECT = "form-control w-full !rounded-md"
TEXTAREA = "form-control w-full !rounded-md"


class OfficeLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(
            attrs={
                "class": "form-control login-input",
                "placeholder": "Username",
                "autocomplete": "username",
            }
        ),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control login-input",
                "placeholder": "Password",
                "autocomplete": "current-password",
            }
        ),
    )


class DocumentTypeForm(forms.ModelForm):
    class Meta:
        model = DocumentType
        fields = ["code", "name", "description", "guidelines", "is_active"]
        labels = {
            "code": "Abbreviation",
            "name": "Document name",
            "is_active": "Available for requests",
        }
        widgets = {
            "code": forms.TextInput(attrs={"class": INPUT}),
            "name": forms.TextInput(attrs={"class": INPUT}),
            "description": forms.Textarea(attrs={"class": TEXTAREA, "rows": 3}),
            "guidelines": forms.Textarea(attrs={"class": TEXTAREA, "rows": 4}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class DocumentRequirementModalForm(forms.ModelForm):
    """Floating modal form for add/edit requirement (document_type set in the view)."""

    class Meta:
        model = DocumentRequirement
        fields = [
            "name",
            "description",
            "is_mandatory",
        ]
        labels = {
            "name": "Requirement name",
            "description": "Instructions",
            "is_mandatory": "Required",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": INPUT, "placeholder": "e.g. Valid school ID"}),
            "description": forms.Textarea(
                attrs={"class": TEXTAREA, "rows": 3, "placeholder": "Upload instructions for students"}
            ),
            "is_mandatory": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class StudentForm(forms.ModelForm):
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={"class": INPUT, "autocomplete": "new-password"}),
        help_text="Required for a new account. Leave blank to keep the current password.",
    )
    middle_name = forms.CharField(required=False, max_length=150, widget=forms.TextInput(attrs={"class": INPUT}))
    course = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": INPUT}))
    year_level = forms.ChoiceField(choices=Profile.YearLevel.choices, widget=forms.Select(attrs={"class": SELECT}))
    contact_number = forms.CharField(required=False, widget=forms.TextInput(attrs={"class": INPUT}))
    address = forms.CharField(required=False, widget=forms.Textarea(attrs={"class": TEXTAREA, "rows": 2}))
    is_active = forms.BooleanField(
        required=False,
        initial=True,
        label="Account is active",
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "is_active"]
        widgets = {
            "username": forms.TextInput(attrs={"class": INPUT}),
            "first_name": forms.TextInput(attrs={"class": INPUT}),
            "last_name": forms.TextInput(attrs={"class": INPUT}),
            "email": forms.EmailInput(attrs={"class": INPUT}),
        }

    def __init__(self, *args, **kwargs):
        self.is_create = kwargs.pop("is_create", False)
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True
        self.fields["email"].required = True
        if self.is_create:
            self.fields["password"].required = True
            self.fields["password"].help_text = "Minimum 8 characters."
        if self.instance and self.instance.pk:
            profile = getattr(self.instance, "profile", None)
            if profile:
                self.fields["middle_name"].initial = profile.middle_name
                self.fields["course"].initial = profile.course
                self.fields["year_level"].initial = profile.year_level or Profile.YearLevel.FIRST
                self.fields["contact_number"].initial = profile.contact_number
                self.fields["address"].initial = profile.address
            self.fields["is_active"].initial = self.instance.is_active
        self.order_fields(
            [
                "first_name",
                "middle_name",
                "last_name",
                "email",
                "course",
                "year_level",
                "username",
                "password",
                "is_active",
                "contact_number",
                "address",
            ]
        )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        queryset = User.objects.filter(username__iexact=username)
        if self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise forms.ValidationError("This username is already taken.")
        return username

    def clean_email(self):
        return (self.cleaned_data.get("email") or "").strip()

    def clean_password(self):
        password = self.cleaned_data.get("password") or ""
        if password:
            validate_password(password, self.instance if self.instance.pk else None)
        elif self.is_create:
            raise forms.ValidationError("Password is required.")
        return password

    @staticmethod
    def _allocate_student_number(user_id: int) -> str:
        base = f"STU-{user_id:05d}"
        if not Profile.objects.filter(student_number__iexact=base).exclude(user_id=user_id).exists():
            return base
        suffix = 1
        while Profile.objects.filter(student_number__iexact=f"{base}-{suffix}").exclude(user_id=user_id).exists():
            suffix += 1
        return f"{base}-{suffix}"

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.STUDENT
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)
        if self.is_create and "is_active" not in self.data:
            user.is_active = True
        else:
            user.is_active = bool(self.cleaned_data.get("is_active"))
        if commit:
            user.save()
            profile = user.profile
            if not profile.student_number:
                profile.student_number = self._allocate_student_number(user.pk)
            profile.middle_name = self.cleaned_data.get("middle_name", "")
            profile.course = self.cleaned_data["course"]
            profile.year_level = self.cleaned_data["year_level"]
            profile.contact_number = self.cleaned_data.get("contact_number", "")
            profile.address = self.cleaned_data.get("address", "")
            profile.full_clean()
            profile.save()
        return user


class StaffForm(forms.ModelForm):
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={"class": INPUT, "autocomplete": "new-password"}),
        help_text="Required for a new account. Leave blank to keep the current password.",
    )
    employee_id = forms.CharField(max_length=30, widget=forms.TextInput(attrs={"class": INPUT}))
    contact_number = forms.CharField(required=False, widget=forms.TextInput(attrs={"class": INPUT}))
    role = forms.ChoiceField(
        choices=[
            (User.Role.STAFF, "Records Personnel"),
            (User.Role.ADMIN, "Administrator"),
        ],
        required=False,
        initial=User.Role.STAFF,
        widget=forms.Select(attrs={"class": SELECT}),
    )
    is_active = forms.BooleanField(
        required=False,
        initial=True,
        label="Account is active",
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "role", "is_active"]
        widgets = {
            "username": forms.TextInput(attrs={"class": INPUT}),
            "first_name": forms.TextInput(attrs={"class": INPUT}),
            "last_name": forms.TextInput(attrs={"class": INPUT}),
            "email": forms.EmailInput(attrs={"class": INPUT}),
        }

    def __init__(self, *args, **kwargs):
        self.is_create = kwargs.pop("is_create", False)
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True
        self.fields["email"].required = True
        if self.is_create:
            self.fields["password"].required = True
            self.fields["password"].help_text = "Minimum 8 characters."
        if self.instance and self.instance.pk:
            profile = getattr(self.instance, "profile", None)
            if profile:
                self.fields["employee_id"].initial = profile.employee_id
                self.fields["contact_number"].initial = profile.contact_number
            self.fields["role"].initial = self.instance.role
            self.fields["is_active"].initial = self.instance.is_active
            # Administrators must stay active — hide the deactivate checkbox on edit.
            if self.instance.is_administrator():
                self.fields.pop("is_active", None)
        self.order_fields(
            [
                "employee_id",
                "first_name",
                "last_name",
                "email",
                "username",
                "role",
                "password",
                "is_active",
                "contact_number",
            ]
        )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        queryset = User.objects.filter(username__iexact=username)
        if self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise forms.ValidationError("This username is already taken.")
        return username

    def clean_employee_id(self):
        employee_id = self.cleaned_data["employee_id"].strip()
        queryset = Profile.objects.filter(employee_id__iexact=employee_id)
        if self.instance.pk:
            queryset = queryset.exclude(user_id=self.instance.pk)
        if queryset.exists():
            raise forms.ValidationError("This employee ID is already registered.")
        return employee_id

    def clean_role(self):
        role = self.cleaned_data.get("role") or User.Role.STAFF
        if role not in {User.Role.STAFF, User.Role.ADMIN}:
            raise forms.ValidationError("Role must be records personnel or administrator.")
        return role

    def clean_password(self):
        password = self.cleaned_data.get("password") or ""
        if password:
            validate_password(password, self.instance if self.instance.pk else None)
        elif self.is_create:
            raise forms.ValidationError("Password is required.")
        return password

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data.get("role") or User.Role.STAFF
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)
        # Administrator accounts cannot be deactivated.
        if user.role == User.Role.ADMIN or (self.instance.pk and self.instance.is_administrator()):
            user.is_active = True
        elif self.is_create and "is_active" not in self.data:
            user.is_active = True
        else:
            user.is_active = bool(self.cleaned_data.get("is_active"))
        if commit:
            user.save()
            profile = user.profile
            profile.employee_id = self.cleaned_data["employee_id"]
            profile.contact_number = self.cleaned_data.get("contact_number", "")
            profile.full_clean()
            profile.save()
        return user


# Keep the previous name so existing imports and tests keep working.
StaffCreateForm = StaffForm


class ReviewForm(forms.Form):
    notes = forms.CharField(
        required=False,
        label="Verification or processing remarks",
        widget=forms.Textarea(
            attrs={
                "class": TEXTAREA,
                "rows": 3,
                "placeholder": "Verification or processing remarks",
                "id": "processing-remarks",
            }
        ),
    )


class RejectForm(forms.Form):
    notes = forms.CharField(
        label="Reason / remarks for return or rejection",
        widget=forms.Textarea(
            attrs={
                "class": TEXTAREA,
                "rows": 3,
                "placeholder": "Reason / remarks for return or rejection",
                "id": "verification-reason",
            }
        ),
    )


class ProcessingNoteForm(forms.Form):
    notes = forms.CharField(
        required=False,
        label="Processing note (optional)",
        widget=forms.Textarea(
            attrs={
                "class": TEXTAREA,
                "rows": 3,
                "placeholder": "Sent to Registrar for signature",
                "id": "processing-note",
            }
        ),
    )


class ReleaseReadyForm(forms.Form):
    notes = forms.CharField(
        required=True,
        label="Release instructions",
        error_messages={"required": "Release instructions are required."},
        widget=forms.Textarea(
            attrs={
                "class": TEXTAREA,
                "rows": 3,
                "placeholder": "What the student should do to claim the document",
                "id": "release-instructions",
            }
        ),
    )


class AssignForm(forms.Form):
    staff = forms.ModelChoiceField(
        queryset=User.objects.filter(role=User.Role.STAFF, is_active=True),
        widget=forms.Select(attrs={"class": SELECT}),
    )
    notes = forms.CharField(required=False, widget=forms.TextInput(attrs={"class": INPUT}))


CLAIMING_METHODS = (
    (ReleaseRecord.DeliveryMethod.CAMPUS_PICKUP, "Student Pickup (In-Person)"),
    (ReleaseRecord.DeliveryMethod.AUTHORIZED_REPRESENTATIVE, "Authorized Representative"),
)


class ReleaseForm(forms.Form):
    recipient_name = forms.CharField(
        label="Receiving person",
        widget=forms.TextInput(
            attrs={
                "class": INPUT,
                "id": "receiving-person",
                "placeholder": "Student's full name",
            }
        ),
    )
    delivery_method = forms.ChoiceField(
        label="Claiming Method",
        choices=CLAIMING_METHODS,
        initial=ReleaseRecord.DeliveryMethod.CAMPUS_PICKUP,
        widget=forms.Select(attrs={"class": SELECT, "id": "claiming-method"}),
    )
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={"class": TEXTAREA, "rows": 2}))

    def __init__(self, *args, student_name="", **kwargs):
        super().__init__(*args, **kwargs)
        student_name = (student_name or "").strip()
        self.fields["recipient_name"].widget.attrs["data-student-name"] = student_name
        if not self.is_bound and student_name:
            self.fields["recipient_name"].initial = student_name


class RequirementCheckForm(forms.Form):
    requirement_id = forms.IntegerField(widget=forms.HiddenInput())
    is_complete = forms.BooleanField(required=False)
    remarks = forms.CharField(required=False, widget=forms.TextInput(attrs={"class": INPUT, "placeholder": "Check remarks"}))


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
