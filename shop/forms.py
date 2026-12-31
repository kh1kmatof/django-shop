from allauth.socialaccount.forms import SignupForm
from django import forms
from .models import Product


class CustomSocialSignupForm(SignupForm):
    first_name = forms.CharField(
        max_length=150,
        required=True,
        label="Ism",
        widget=forms.TextInput(attrs={'placeholder': 'Ismingiz'}),
    )
    last_name = forms.CharField(
        max_length=150,
        required=False,
        label="Familiya",
        widget=forms.TextInput(attrs={'placeholder': 'Familiyangiz'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        user = self.sociallogin.user
        extra = self.sociallogin.account.extra_data or {}

        first_name = user.first_name or extra.get('given_name', '')
        last_name = user.last_name or extra.get('family_name', '')

        self.initial['first_name'] = first_name
        self.initial['last_name'] = last_name
        self.fields['first_name'].initial = first_name
        self.fields['last_name'].initial = last_name

        if 'username' in self.fields:
            self.fields['username'].label = "Username"
            self.fields['username'].widget.attrs['placeholder'] = "Masalan: nodir"

        if 'email' in self.fields:
            self.fields['email'].label = "Elektron pochta"
            self.fields['email'].widget.attrs['readonly'] = 'readonly'

    def save(self, request):
        user = super().save(request)
        user.first_name = self.cleaned_data.get('first_name', '').strip()
        user.last_name = self.cleaned_data.get('last_name', '').strip()
        user.save()
        return user


class DashboardProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            'name_uz', 'name_ru', 'name_en',
            'category', 'brand', 'badge',
            'price', 'old_price', 'stock', 'rating',
            'is_popular', 'image',
            'description_uz', 'description_ru', 'description_en',
            'specs',
        ]
        widgets = {
            'description_uz': forms.Textarea(attrs={'rows': 3}),
            'description_ru': forms.Textarea(attrs={'rows': 3}),
            'description_en': forms.Textarea(attrs={'rows': 3}),
            'specs': forms.Textarea(attrs={'rows': 5, 'placeholder': 'Ekran: 6.9\" OLED 120Hz\nProtsessor: A20 Pro\nXotira: 512 GB'}),
        }
