import re
from django.db import models
from datetime import datetime, timedelta
from django.forms import ValidationError
from django.utils import timezone
from django.core.validators import RegexValidator
from core import settings
from django.utils.timezone import now
from django.conf import settings
from decimal import Decimal
from datetime import datetime
from django.db import models

alphanumeric_validator = RegexValidator(
    regex=r'^\d{6}[A-Za-z]$',
    message='Field must be 6 digits followed by a letter (e.g., 075125G)'
)

class Agent(models.Model):
    first_name = models.CharField(max_length=50, blank=True, null=False)
    second_name = models.CharField(max_length=50, blank=True, null=True)
    surname = models.CharField(max_length=50, blank=True, null=False)
    
    nr = models.CharField(
        max_length=12,  # Maximum length based on "292763255R35"
        blank=False,  # Force this to be filled in forms
        null=False,
        validators=[  # Keep the regex validator
            RegexValidator(
                regex=r'^\d{8,9}R\d{2}$',
                message="NR must be in the format 29276325R35 or 292763255R35",
            )
        ],
        verbose_name="Agent Number"
    )
    
    dob = models.DateTimeField(blank=True, null=True)  # Date of birth
    
    sex = models.CharField(max_length=50, blank=True, null=False)
    mobile_no = models.CharField(max_length=50, blank=True, null=True)
    date_created = models.DateTimeField(default=datetime.now, blank=True, null=True)
    

    def clean(self):
        """
        Ensure that the agent's date of birth is not less than 18 years from date_created.
        """
        if self.dob:
            age = (self.date_created - self.dob).days / 365.25  # Calculate age in years
            if age < 18:
                raise ValidationError('Agent must be at least 18 years old.')

    def __str__(self):
        return f"{self.first_name} {self.surname}" if self.first_name else "Unnamed Agent"


class AgentActivity(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Completed', 'Completed'),
    )

    agent = models.ForeignKey(Agent, on_delete=models.CASCADE)
    amount_given = models.DecimalField(max_digits=10, decimal_places=2)
    estimated_scrap_weight = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    amount_returned = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, default=0.00)
    scrap_delivered_weight = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, default=0.00)
    date_collected = models.DateField(default=datetime.now)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')

    # Updated scrap price per KG ($1.10) as Decimal
    SCRAP_PRICE_PER_KG = Decimal('1.10')  # Use Decimal for correct arithmetic
    
    @property
    def balance(self):
        # Adjust the total used calculation based on the new scrap price
        total_used = self.amount_returned + (self.scrap_delivered_weight * self.SCRAP_PRICE_PER_KG)
        return self.amount_given - total_used

    def save(self, *args, **kwargs):
        # Automatically set status to 'Completed' if the balance is zero or less
        if self.balance <= 0:
            self.status = 'Completed'
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Activity for {self.agent} - {self.status} - {self.scrap_delivered_weight} KG delivered"


from django.db import models

class Production(models.Model):
    date_to_furnace = models.DateField()
    total_weight_deposited_in_furnace = models.FloatField()
    cane = models.FloatField(default=0)
    steel = models.FloatField(default=0)
    radiator = models.FloatField(default=0)
    general = models.FloatField(default=0)
    aluminum = models.FloatField(default=0)
    output = models.FloatField(null=True, blank=True)  # Initially empty
    burning_loss = models.FloatField(editable=False, null=True, blank=True)  # Auto-calculated

    def save(self, *args, **kwargs):
        # Only calculate burning loss if output is available
        if self.output is not None:
            self.burning_loss = self.total_weight_deposited_in_furnace - self.output
        else:
            self.burning_loss = None  # Keep it empty until output is recorded
        
        super().save(*args, **kwargs)

    def material_percentages(self):
        """
        Returns the percentage of each material relative to the total weight deposited.
        """
        total = self.total_weight_deposited_in_furnace
        if total > 0:
            return {
                'cane_percent': (self.cane / total) * 100,
                'steel_percent': (self.steel / total) * 100,
                'radiator_percent': (self.radiator / total) * 100,
                'general_percent': (self.general / total) * 100,
                'aluminum_percent': (self.aluminum / total) * 100,
            }
        return {
            'cane_percent': 0,
            'steel_percent': 0,
            'radiator_percent': 0,
            'general_percent': 0,
            'aluminum_percent': 0,
        }

