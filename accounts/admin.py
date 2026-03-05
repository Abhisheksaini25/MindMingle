from django.contrib import admin
from accounts.models import UserProfile

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('email', 'name', 'role', 'created_at')
    list_filter = ('role',)
    search_fields = ('email', 'name')
    readonly_fields = ('supabase_uid', 'created_at', 'updated_at')
