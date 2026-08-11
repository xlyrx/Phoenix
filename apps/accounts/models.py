from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom user model for Phoenix.
    """
    email = models.EmailField(unique=True)
