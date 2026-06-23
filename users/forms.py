from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column
from django.contrib.auth.forms import AuthenticationForm
from django.forms.widgets import PasswordInput
from django_select2.forms import *  # Import if needed for Select2 fields
from .models import User 


# User creation form
class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']  # ✅ Added username

        widgets = {
            'password1': PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter password'}),
            'password2': PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm password'})
        }

    def clean_username(self):
        """Ensure the username is unique."""
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("This username is already taken. Please choose another.")
        return username

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.layout = Layout(
            Row(
                Column('username', css_class='form-group col-md-6 mb-0'),  # ✅ Added username
                css_class='form-row'
            ),
            Row(
                Column('first_name', css_class='form-group col-md-6 mb-0'),
                Column('last_name', css_class='form-group col-md-6 mb-0'),
                css_class='form-row'
            ),
            Row(
                Column('email', css_class='form-group col-md-6 mb-0'),
                css_class='form-row'
            ),
            'password1',
            'password2',
        )

class ProfileForm(forms.ModelForm):
    class Meta:
        model = User  # ✅ Use custom User model
        fields = ['first_name', 'last_name', 'email']
        
        help_texts = {
            'email': 'Important for password recovery',
        }
        
    def __init__(self, *args, **kwargs):
        super(ProfileForm, self).__init__(*args, **kwargs)
        # Disable first_name and last_name fields
        self.fields['first_name'].disabled = True
        self.fields['last_name'].disabled = True
        
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.form_method = 'post'
        self.helper.layout = Layout(
            Row(
                Column('first_name', css_class='form-group col-md-6 mb-0'),
                Column('last_name', css_class='form-group col-md-6 mb-0'),
                css_class='form-row'
            ),
            Row(
                Column('email', css_class='form-group col-md-6 mb-0'),
                css_class='form-row'
            ),
        )


class UpdateUser(forms.ModelForm):
    class Meta:
        model = User  # ✅ Use custom User model
        exclude = ('password', 'last_login', 'is_staff', 'is_superuser', 'groups', 'user_permissions', 'date_joined')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.layout = Layout(
            Row(
                Column('first_name', css_class='form-group col-md-6 mb-0'),
                Column('last_name', css_class='form-group col-md-6 mb-0'),
                css_class='form-row'
            ),
            'is_active',
            Row(
                Column('email', css_class='form-group col-md-6 mb-0'),
                css_class='form-row'
            ),
        )
