"""
User profile model stored in Supabase Postgres.
The actual authentication happens via Supabase Auth (JWT).
This model stores application-specific user data.
"""
from django.db import models


class UserProfile(models.Model):
    """Application user profile linked to Supabase Auth user."""
    
    ROLE_CHOICES = [
        ('user', 'User'),
        ('admin', 'Admin'),
    ]
    
    supabase_uid = models.CharField(max_length=255, unique=True, db_index=True,
                                     help_text="Supabase Auth user ID (UUID)")
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=255, blank=True, default='')
    avatar_url = models.URLField(blank=True, default='')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='user')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'user_profiles'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name or self.email} ({self.role})"
    
    @property
    def is_admin(self):
        return self.role == 'admin'
