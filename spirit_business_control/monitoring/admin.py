from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Formula, User

admin.site.site_header = 'Spirit Business Control'


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (('Роль в системе', {'fields': ('role',)}),)
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_active')


@admin.register(Formula)
class FormulaAdmin(admin.ModelAdmin):
    list_display = ('name', 'expression', 'author', 'created_at')
