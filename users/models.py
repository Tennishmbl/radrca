# users/models.py
from django.db import models
from django.contrib.auth.models import AbstractUser
from .managers import CustomUserManager  # Import your custom manager

class User(AbstractUser):
    username = models.CharField(max_length=150, unique=True)

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = []  # No other fields required for creating a user

    # Set the custom manager for this model
    objects = CustomUserManager()

    def __str__(self):
        return self.username
