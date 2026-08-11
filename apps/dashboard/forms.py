from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils.text import slugify

from apps.feedback.models import Feedback
from apps.products.models import Product


User = get_user_model()


class PhoenixAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label="Email or username",
        widget=forms.TextInput(
            attrs={
                "autofocus": True,
                "autocomplete": "username",
                "placeholder": "you@example.com",
            }
        ),
    )


class SignupForm(UserCreationForm):
    shop_name = forms.CharField(
        max_length=150,
        label="Shop or brand name",
        widget=forms.TextInput(
            attrs={"placeholder": "e.g. North Studio"}
        ),
    )

    class Meta:
        model = User
        fields = ("first_name", "email")
        widgets = {
            "first_name": forms.TextInput(attrs={"placeholder": "Your name"}),
            "email": forms.EmailInput(attrs={"placeholder": "you@example.com"}),
        }

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "An account with this email address already exists."
            )
        return email

    def _unique_username(self):
        email_prefix = self.cleaned_data["email"].split("@", 1)[0]
        base = slugify(email_prefix)[:130] or "seller"
        candidate = base
        suffix = 2
        while User.objects.filter(username=candidate).exists():
            candidate = f"{base}-{suffix}"
            suffix += 1
        return candidate

    def save(self, commit=True):
        self.instance.username = self._unique_username()
        self.instance.email = self.cleaned_data["email"]
        return super().save(commit=commit)


class ProductForm(forms.ModelForm):
    materials_input = forms.CharField(
        required=False,
        label="Materials",
        help_text="Separate values with commas.",
    )
    tags_input = forms.CharField(
        required=False,
        label="Marketplace tags",
        help_text="Up to 13 focused tags, separated with commas.",
    )
    keywords_input = forms.CharField(
        required=False,
        label="SEO keywords",
        help_text="Separate search phrases with commas.",
    )

    class Meta:
        model = Product
        fields = (
            "title",
            "status",
            "sku",
            "category",
            "description",
            "price",
            "currency",
            "quantity",
            "brand",
            "primary_color",
            "secondary_color",
            "size",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 7}),
            "currency": forms.TextInput(attrs={"maxlength": 3}),
            "quantity": forms.NumberInput(attrs={"min": 0}),
        }

    def __init__(self, *args, tenant=None, **kwargs):
        self.tenant = tenant
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["materials_input"].initial = ", ".join(
                self.instance.materials
            )
            self.fields["tags_input"].initial = ", ".join(self.instance.tags)
            self.fields["keywords_input"].initial = ", ".join(
                self.instance.keywords
            )

    @staticmethod
    def _split_values(value, limit=None):
        values = []
        for item in value.split(","):
            normalized = item.strip()
            if normalized and normalized not in values:
                values.append(normalized)
        return values[:limit] if limit else values

    def clean_currency(self):
        currency = self.cleaned_data["currency"].upper()
        if len(currency) != 3 or not currency.isalpha():
            raise forms.ValidationError("Use a three-letter currency code.")
        return currency

    def clean_sku(self):
        sku = self.cleaned_data["sku"].strip()
        if sku and self.tenant:
            queryset = Product.objects.filter(tenant=self.tenant, sku=sku)
            if self.instance and self.instance.pk:
                queryset = queryset.exclude(pk=self.instance.pk)
            if queryset.exists():
                raise forms.ValidationError(
                    "This SKU is already used in the current workspace."
                )
        return sku

    def save(self, commit=True):
        product = super().save(commit=False)
        product.materials = self._split_values(
            self.cleaned_data["materials_input"]
        )
        product.tags = self._split_values(
            self.cleaned_data["tags_input"], limit=13
        )
        product.keywords = self._split_values(
            self.cleaned_data["keywords_input"]
        )
        if commit:
            product.save()
        return product


class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ("category", "message", "rating")
        widgets = {
            "message": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "Tell us what would make Phoenix more useful…",
                }
            ),
            "rating": forms.NumberInput(attrs={"min": 1, "max": 5}),
        }

    def clean_rating(self):
        rating = self.cleaned_data.get("rating")
        if rating is not None and not 1 <= rating <= 5:
            raise forms.ValidationError("Rating must be between 1 and 5.")
        return rating
