from django import forms
from django.utils import timezone

from accounts.models import User
from inventory.models import Category, Equipment, Location
from reports.models import SystemSetting


BASE_INPUT_CLASS = "form-control"
BASE_SELECT_CLASS = "form-select"
BASE_CHECK_CLASS = "form-check-input"


class StyledFormMixin:
    def apply_valex_classes(self):
        for field_name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", BASE_CHECK_CLASS)
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs.setdefault("class", BASE_SELECT_CLASS)
            elif isinstance(widget, forms.FileInput):
                widget.attrs.setdefault("class", "form-control")
            else:
                widget.attrs.setdefault("class", BASE_INPUT_CLASS)


class LoginForm(StyledFormMixin, forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "placeholder": "e.g. jdelacruz",
                "autofocus": True,
                "autocomplete": "username",
                "autocapitalize": "none",
                "spellcheck": "false",
            }
        ),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "Enter your password",
                "id": "signin-password",
                "autocomplete": "current-password",
            }
        )
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_valex_classes()


class CategoryForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "code", "description", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_valex_classes()


class LocationForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Location
        fields = ["name", "code", "building", "room_number", "location_type", "description", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_valex_classes()


class EquipmentForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Equipment
        fields = [
            "name",
            "asset_code",
            "serial_number",
            "category",
            "brand",
            "model",
            "description",
            "location",
            "laboratory_or_office",
            "total_quantity",
            "condition",
            "acquisition_date",
            "acquisition_cost",
            "assigned_custodian",
            "image",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "acquisition_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.filter(is_active=True)
        loc_qs = Location.objects.filter(is_active=True)
        if user and user.is_custodian_role and user.assigned_locations.exists():
            loc_qs = user.assigned_locations.filter(is_active=True)
        self.fields["location"].queryset = loc_qs
        self.fields["assigned_custodian"].queryset = User.objects.filter(
            role__in=[User.Role.CUSTODIAN, User.Role.ADMINISTRATOR],
            is_active=True,
        )
        self.apply_valex_classes()

    def clean_serial_number(self):
        val = self.cleaned_data.get("serial_number")
        if val is None:
            return None
        return val.strip() or None


class IssuanceForm(StyledFormMixin, forms.Form):
    expected_return_at = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
    )
    condition_before_release = forms.ChoiceField(choices=Equipment.Condition.choices)
    accessories_included = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "e.g. Power cord, carrying case, HDMI cable"}),
    )
    release_remarks = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Optional notes upon release"}),
    )

    def __init__(self, *args, equipment=None, default_return=None, **kwargs):
        super().__init__(*args, **kwargs)
        if equipment and not self.is_bound:
            self.fields["condition_before_release"].initial = equipment.condition
        if default_return and not self.is_bound:
            self.fields["expected_return_at"].initial = timezone.localtime(default_return).strftime(
                "%Y-%m-%dT%H:%M"
            )
        self.apply_valex_classes()


class ReturnForm(StyledFormMixin, forms.Form):
    condition_on_return = forms.ChoiceField(choices=Equipment.Condition.choices)
    missing_accessories = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "List any missing accessories, if applicable"}),
    )
    damage_reported = forms.BooleanField(required=False)
    damage_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Describe observed damages (required if damaged)"}),
    )
    return_remarks = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Return inspection remarks"}),
    )
    return_photo = forms.ImageField(required=False)

    def __init__(self, *args, borrowing=None, **kwargs):
        super().__init__(*args, **kwargs)
        if borrowing and not self.is_bound:
            self.fields["condition_on_return"].initial = borrowing.condition_before_release
        self.apply_valex_classes()


class UserManageForm(StyledFormMixin, forms.ModelForm):
    password = forms.CharField(
        required=False,
        min_length=8,
        widget=forms.PasswordInput(attrs={"placeholder": "Leave blank to keep existing password"}),
        help_text="Minimum 8 characters. Required when creating a new account.",
    )

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "role",
            "university_id",
            "department",
            "phone_number",
            "assigned_locations",
            "is_active",
        ]
        widgets = {
            "assigned_locations": forms.SelectMultiple(attrs={"size": 4}),
        }

    def __init__(self, *args, is_create=False, fixed_role=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.is_create = is_create
        self.fields["assigned_locations"].queryset = Location.objects.filter(is_active=True)
        if is_create:
            self.fields["password"].required = True
            self.fields["password"].widget.attrs["placeholder"] = "Minimum 8 characters"
        if fixed_role:
            self.fields["role"].initial = fixed_role
        self.apply_valex_classes()

    def clean_university_id(self):
        val = self.cleaned_data.get("university_id")
        if val is None:
            return None
        return val.strip() or None

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)
        if commit:
            user.save()
            self.save_m2m()
        return user


class ProfileForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "department", "phone_number"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_valex_classes()


class SystemSettingForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = SystemSetting
        fields = [
            "institution_name",
            "default_max_borrow_days",
            "return_reminder_hours_before",
            "allow_borrower_qr_scan",
            "require_approval_for_reservations",
            "support_email",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_valex_classes()
