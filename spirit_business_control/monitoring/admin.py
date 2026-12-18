from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    Article, AuditLog, CalculationResult, Category, Department,
    FeedbackMessage, Formula, Indicator, Notification, Report,
    UploadedFile, User, UserProfile, Variable,
)

admin.site.site_header = 'Spirit Business Control'
admin.site.site_title = 'Spirit Business Control'


class VariableInline(admin.TabularInline):
    model = Variable
    extra = 1


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (('Роль в системе', {'fields': ('role',)}),)
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_active')
    list_filter = ('role', 'is_active')


@admin.register(Formula)
class FormulaAdmin(admin.ModelAdmin):
    list_display = ('name', 'expression', 'department', 'author', 'is_active', 'created_at')
    list_filter = ('is_active', 'department')
    search_fields = ('name', 'expression')
    inlines = [VariableInline]


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'head', 'created_at')
    search_fields = ('name', 'code')


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'department', 'position', 'phone')
    list_filter = ('department',)


@admin.register(CalculationResult)
class CalculationResultAdmin(admin.ModelAdmin):
    list_display = ('formula_name', 'user', 'result', 'created_at')
    list_filter = ('user',)


@admin.register(Indicator)
class IndicatorAdmin(admin.ModelAdmin):
    list_display = ('name', 'department', 'period', 'kind', 'plan_value', 'fact_value')
    list_filter = ('kind', 'department', 'period')


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'department', 'status', 'created_at')
    list_filter = ('status',)


@admin.register(UploadedFile)
class UploadedFileAdmin(admin.ModelAdmin):
    list_display = ('original_name', 'owner', 'size', 'uploaded_at')


@admin.register(FeedbackMessage)
class FeedbackMessageAdmin(admin.ModelAdmin):
    list_display = ('subject', 'name', 'email', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('subject', 'email', 'message')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'author', 'is_published', 'created_at')
    list_filter = ('is_published', 'category')
    prepopulated_fields = {'slug': ('title',)}
    search_fields = ('title', 'body')


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('action', 'user', 'object_type', 'ip_address', 'created_at')
    list_filter = ('action',)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'is_read', 'created_at')
    list_filter = ('is_read',)


admin.site.register(Variable)