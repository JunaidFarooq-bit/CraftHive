from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display  = ('email', 'full_name', 'user_type', 'is_email_verified', 'is_active', 'date_joined')
    list_filter   = ('user_type', 'is_email_verified', 'is_active', 'is_staff')
    search_fields = ('email', 'first_name', 'last_name', 'phone_number')
    ordering      = ('-date_joined',)

    # Add our custom fields to the default UserAdmin fieldsets
    fieldsets = UserAdmin.fieldsets + (
        ('CraftHive Fields', {
            'fields': ('user_type', 'phone_number', 'is_email_verified', 'date_of_birth'),
        }),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('CraftHive Fields', {
            'fields': ('user_type', 'phone_number'),
        }),
    )