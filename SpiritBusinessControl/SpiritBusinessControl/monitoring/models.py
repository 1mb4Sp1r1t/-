from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Сотрудник предприятия с ролью в системе."""

    class Role(models.TextChoices):
        ADMIN = 'admin', 'Администратор'
        DIRECTOR = 'director', 'Директор'
        MANAGER = 'manager', 'Менеджер'

    role = models.CharField('Роль', max_length=20,
                            choices=Role.choices, default=Role.MANAGER)

    REQUIRED_FIELDS = ['role']  # роль спрашивается при createsuperuser

    @property
    def is_admin(self):
        return self.is_superuser or self.role == self.Role.ADMIN

    @property
    def is_director(self):
        return self.role == self.Role.DIRECTOR

    @property
    def can_manage_users(self):
        """Доступ к вкладке «Сотрудники»."""
        return self.is_admin or self.is_director

    class Meta:
        verbose_name = 'Сотрудник'
        verbose_name_plural = 'Сотрудники'

    def __str__(self):
        return f'{self.username} ({self.get_role_display()})'


class Formula(models.Model):
    """Формула расчёта прибыльности с переменными и их значениями."""
    name = models.CharField('Название формулы', max_length=200)
    expression = models.CharField('Выражение', max_length=500,
                                  help_text='Например: revenue - costs')
    variables = models.JSONField('Переменные', default=dict)  # {"revenue": 1500000, ...}
    author = models.ForeignKey(User, on_delete=models.CASCADE,
                               related_name='formulas', verbose_name='Автор')
    created_at = models.DateTimeField('Создана', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Формула'
        verbose_name_plural = 'Формулы'

    def __str__(self):
        return self.name
class Department(models.Model):
    """Отдел предприятия — разрез аналитики прибыльности."""
    name = models.CharField('Название отдела', max_length=150, unique=True)
    code = models.CharField('Код отдела', max_length=20, unique=True)
    head = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='headed_departments',
        verbose_name='Руководитель отдела',
    )
    description = models.TextField('Описание', blank=True)
    created_at = models.DateTimeField('Создан', auto_now_add=True)

    class Meta:
        verbose_name = 'Отдел'
        verbose_name_plural = 'Отделы'
        ordering = ['name']

    def __str__(self):
        return self.name


class UserProfile(models.Model):
    """Расширенный профиль сотрудника (личная карточка)."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='profile', verbose_name='Пользователь',
    )
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='employees', verbose_name='Отдел',
    )
    position = models.CharField('Должность', max_length=150, blank=True)
    phone = models.CharField('Телефон', max_length=30, blank=True)
    avatar = models.FileField('Аватар', upload_to='avatars/', blank=True)
    bio = models.TextField('О себе', blank=True)
    updated_at = models.DateTimeField('Обновлён', auto_now=True)

    class Meta:
        verbose_name = 'Профиль сотрудника'
        verbose_name_plural = 'Профили сотрудников'

    def __str__(self):
        return f'Профиль: {self.user.username}'