from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from crispy_forms.helper import FormHelper
from crispy_forms.layout import *
from crispy_forms.bootstrap import Field
from django import forms
from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Sum
from .models import * 
from django.forms.widgets import PasswordInput, TextInput
from crispy_forms.layout import Layout, Row, Column
from django.forms.widgets import SelectMultiple
from django.core.exceptions import ValidationError
import re
from decimal import Decimal
from .models import AgentActivity



class AgentForm(forms.ModelForm):
    class Meta:
        model = Agent
        fields = [
            'first_name', 'second_name', 'surname', 'nr', 'dob',
            'sex', 'mobile_no', 'date_created', 
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter First Name'}),
            'second_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter Second Name'}),
            'surname': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter Surname'}),
            'nr': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter National Reg Number'}),
            'dob': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'sex': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter Sex'}),
            'mobile_no': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter Mobile Number'}),
            'date_created': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            
        }
        labels = {
            'first_name': 'First Name',
            'second_name': 'Second Name',
            'surname': 'Surname',
            'nr': 'National Reg Number',
            'dob': 'Date of Birth',
            'sex': 'Sex',
            'mobile_no': 'Mobile Number',
            'date_created': 'Date Created',
           
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Row(
                Column('first_name', css_class='form-group col-md-6 mb-0'),
                Column('second_name', css_class='form-group col-md-6 mb-0'),
            ),
            Row(
                Column('surname', css_class='form-group col-md-6 mb-0'),
                Column('nr', css_class='form-group col-md-6 mb-0'),
            ),
            Row(
                Column('sex', css_class='form-group col-md-6 mb-0'),
                Column('dob', css_class='form-group col-md-6 mb-0'),
            ),
            Row(
                Column('date_created', css_class='form-group col-md-6 mb-0'),
                Column('mobile_no', css_class='form-group col-md-6 mb-0'),
            ),
            
        )

    def clean_mobile_no(self):
        mobile_no = self.cleaned_data.get('mobile_no')
        
        # Check if the phone number contains only digits
        if mobile_no and not mobile_no.isdigit():
            raise ValidationError("Mobile number must contain only digits.")
        
        # Check if the phone number length is exactly 10 digits
        if mobile_no and len(mobile_no) != 10:
            raise ValidationError("Mobile number must be exactly 10 digits long.")
        
        return mobile_no

    def clean_nr(self):
        nr = self.cleaned_data.get('nr')

        # Check if the agent number (nr) already exists in the database
        if Agent.objects.filter(nr=nr).exists():
            raise ValidationError(f"The agent number '{nr}' is already taken.")
        
        return nr

##########################################################################################################################

class AgentActivityForm(forms.ModelForm):
    # Add extra field for weight of scrap bought
    kg_bought = forms.DecimalField(label='Weight of Scrap Bought (kg)', max_digits=10, decimal_places=2)
    
    # You can also add the 'change' field that will be calculated after the form submission
    change = forms.DecimalField(label='Change to Return ($)', required=False, disabled=True)
    
    # estimated_scrap_weight will be automatically calculated, but hidden from the user
    estimated_scrap_weight = forms.DecimalField(
        label='Estimated Scrap Weight (kg)', 
        required=False, 
        disabled=True,
        widget=forms.HiddenInput()  # Hides the field from the form
    )
    
    # Status is also hidden from the form
    status = forms.CharField(
        required=False,
        widget=forms.HiddenInput()  # Hides the status field from the user
    )

    class Meta:
        model = AgentActivity
        fields = ['amount_given', 'estimated_scrap_weight', 'amount_returned', 'scrap_delivered_weight', 'kg_bought', 'change', 'status']  # Include 'status'

    def __init__(self, *args, **kwargs):
        agent = kwargs.pop('agent', None)  # Get the agent from the view
        super().__init__(*args, **kwargs)
        if agent:
            self.instance.agent = agent

    def clean(self):
        cleaned_data = super().clean()
        
        amount_given = cleaned_data.get('amount_given')
        kg_bought = cleaned_data.get('kg_bought')
        status = cleaned_data.get('status')  # Get the agent activity status
        
        # Handle cases where kg_bought might be missing or zero
        if kg_bought is None or kg_bought <= 0:
            raise forms.ValidationError("The weight of scrap bought must be greater than 0.")
        
        # Convert price_per_kg to Decimal to avoid type mismatch
        price_per_kg = Decimal('1.10')  # Assuming $1.10 per kg
        
        # Calculate estimated scrap weight (assuming it's directly proportional to kg bought)
        estimated_scrap_weight = amount_given / price_per_kg
        
        # Add the estimated_scrap_weight to the cleaned data
        cleaned_data['estimated_scrap_weight'] = round(estimated_scrap_weight, 2)

        # Calculate the total cost of the scrap
        total_cost = kg_bought * price_per_kg

        # Handle pending balance logic
        # Check if there is a pending activity for the agent
        last_activity = AgentActivity.objects.filter(agent=self.instance.agent, status='pending').last()

        if last_activity:
            # If the last activity is pending, check for the balance and add it to the new amount given
            last_balance = last_activity.balance if last_activity.balance is not None else Decimal('0.00')  # Ensure balance is a valid Decimal
            
            # Add the previous balance to the current given amount
            amount_given += last_balance

            # Mark the last job as completed
            last_activity.status = 'completed'
            last_activity.save()

            # Reset the pending balance in the previous activity to 0
            last_activity.balance = Decimal('0.00')
            last_activity.save()

        # Automatically set the status based on whether there's a pending balance or enough funds given
        if amount_given >= total_cost:
            self.instance.status = 'open'  # Set status to 'open' if the amount given covers the total cost
        else:
            self.instance.status = 'pending'  # Otherwise, set status to 'pending'

        # Calculate the change (if any) after considering the total cost and the amount given
        if amount_given and total_cost < amount_given:
            change = amount_given - total_cost
            cleaned_data['change'] = round(change, 2)
        else:
            cleaned_data['change'] = 0  # If no change or insufficient funds, set to 0

        return cleaned_data

from crispy_forms.helper import FormHelper

class DepositionForm(forms.ModelForm):
    class Meta:
        model = Production
        fields = [
            'date_to_furnace', 
            'total_weight_deposited_in_furnace', 
            'cane', 
            'steel', 
            'radiator', 
            'general', 
            'aluminum'
        ]
        widgets = {
            'date_to_furnace': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'total_weight_deposited_in_furnace': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'cane': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'steel': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'radiator': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'general': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'aluminum': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }
        labels = {
            'date_to_furnace': 'Date to Furnace',
            'total_weight_deposited_in_furnace': 'Total Weight Deposited in Furnace',
            'cane': 'Cane',
            'steel': 'Steel',
            'radiator': 'Radiator',
            'general': 'General',
            'aluminum': 'Aluminum',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Row(
                Column('date_to_furnace', css_class='form-group col-md-6 mb-0'),
                Column('total_weight_deposited_in_furnace', css_class='form-group col-md-6 mb-0'),
            ),
            Row(
                Column('cane', css_class='form-group col-md-6 mb-0'),
                Column('steel', css_class='form-group col-md-6 mb-0'),
            ),
            Row(
                Column('radiator', css_class='form-group col-md-6 mb-0'),
                Column('general', css_class='form-group col-md-6 mb-0'),
            ),
            Row(
                Column('aluminum', css_class='form-group col-md-6 mb-0'),
            ),
        )

    def clean(self):
        cleaned_data = super().clean()

        total_weight = cleaned_data.get('total_weight_deposited_in_furnace')
        cane = cleaned_data.get('cane', 0) or 0
        steel = cleaned_data.get('steel', 0) or 0
        radiator = cleaned_data.get('radiator', 0) or 0
        general = cleaned_data.get('general', 0) or 0
        aluminum = cleaned_data.get('aluminum', 0) or 0

        total_material_weight = cane + steel + radiator + general + aluminum

        if total_weight is not None and total_material_weight != total_weight:
            raise forms.ValidationError(
                "The sum of individual material weights should be equal to the total weight deposited in the furnace."
            )
       
        return cleaned_data

class OutputForm(forms.ModelForm):
    class Meta:
        model = Production
        fields = ['output']

    def clean_output(self):
        output = self.cleaned_data.get('output')
        if output is not None and output < 0:
            raise forms.ValidationError("Output cannot be negative.")
        return output
