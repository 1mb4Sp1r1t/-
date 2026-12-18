"""
Модели приложения monitoring — Spirit Business Control.

Порядок классов важен: модель, на которую ссылается ForeignKey/OneToOneField,
объявляется раньше модели-источника. Это устраняет ошибки PyCharm
"Unresolved reference" и делает код читаемым.

Состав БД (14 собственных таблиц):
    User, Department, UserProfile, Formula, Variable, CalculationResult,
    Indicator, Report, UploadedFile, FeedbackMessage, Category, Article,
    AuditLog, Notification.
"""
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models

from .calculations import calculate as evaluate_expression


# ---------------------------------------------------------------------------
# 1. Пользователь и роли
# ---------------------------------------------------------------------------
class User(AbstractUser):
    """Сотрудник предприятия с ролью в системе."""

    class Role(models.TextChoices):
        ADMIN = 'admin', 'Администратор'
        DIRECTOR = 'director', 'Директор'
        MANAGER = 'manager', 'Менеджер'

    role = models.CharField('Роль', max_length=20,
                            choices=Role.choices, default=Role.MANAGER)

    REQUIRED_FIELDS = ['role']  # роль спрашивается при createsuperuser

    class Meta:
        verbose_name = 'Сотрудник'
        verbose_name_plural = 'Сотрудники'

    def __str__(self):
        return f'{self.username} ({self.get_role_display()})'

    @property
    def is_admin(self):
        return self.is_superuser or self.role == self.Role.ADMIN

    @property
    def is_director(self):
        return self.role == self.Role.DIRECTOR

    @property
    def can_manage_users(self):
        """Доступ к вкладке «Сотрудники» и панели администратора."""
        return self.is_admin or self.is_director


# ---------------------------------------------------------------------------
# 2. Отделы предприятия
# ---------------------------------------------------------------------------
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


# ---------------------------------------------------------------------------
# 3. Профиль сотрудника
# ---------------------------------------------------------------------------
class UserProfile(models.Model):
    """Расширенная карточка сотрудника (создаётся автоматически по сигналу)."""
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

    @property
    def display_name(self):
        return self.user.get_full_name() or self.user.username


# ---------------------------------------------------------------------------
# 4. Формулы расчёта
# ---------------------------------------------------------------------------
class Formula(models.Model):
    """Формула расчёта прибыльности; значения хранятся в таблице Variable."""
    name = models.CharField('Название формулы', max_length=200)
    expression = models.CharField('Выражение', max_length=500,
                                  help_text='Например: revenue - costs - tax')
    description = models.TextField('Описание', blank=True)
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='formulas', verbose_name='Отдел',
    )
    is_active = models.BooleanField('Активна', default=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='formulas', verbose_name='Автор',
    )
    created_at = models.DateTimeField('Создана', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлена', auto_now=True)

    class Meta:
        verbose_name = 'Формула'
        verbose_name_plural = 'Формулы'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    @property
    def variables(self):
        """Словарь {имя: значение} — совместимость с вычислителем и шаблонами."""
        return {item.name: item.value for item in self.variable_items.all()}

    def set_variables(self, data: dict):
        """Полностью заменяет набор переменных формулы (вызывать после save())."""
        self.variable_items.all().delete()
        Variable.objects.bulk_create([
            Variable(formula=self, name=name, value=value, order=index)
            for index, (name, value) in enumerate(data.items())
        ])

    def calculate(self):
        """Вычисляет формулу на её текущих переменных."""
        return evaluate_expression(self.expression, self.variables)


# ---------------------------------------------------------------------------
# 5. Переменные формул
# ---------------------------------------------------------------------------
class Variable(models.Model):
    """Переменная формулы: имя и количественное значение."""
    formula = models.ForeignKey(
        Formula, on_delete=models.CASCADE,
        related_name='variable_items', verbose_name='Формула',
    )
    name = models.CharField('Имя переменной', max_length=50)
    value = models.FloatField('Значение')
    order = models.PositiveSmallIntegerField('Порядок', default=0)

    class Meta:
        verbose_name = 'Переменная'
        verbose_name_plural = 'Переменные'
        ordering = ['order', 'id']
        constraints = [
            models.UniqueConstraint(fields=['formula', 'name'],
                                    name='unique_variable_per_formula'),
        ]

    def __str__(self):
        return f'{self.name} = {self.value}'


# ---------------------------------------------------------------------------
# 6. История расчётов
# ---------------------------------------------------------------------------
class CalculationResult(models.Model):
    """Запись истории расчётов для личного кабинета и отчётов."""
    formula = models.ForeignKey(
        Formula, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='calculations', verbose_name='Формула',
    )
    formula_name = models.CharField('Название формулы (снимок)', max_length=200)
    expression = models.CharField('Выражение (снимок)', max_length=500)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='calculations', verbose_name='Кто рассчитал',
    )
    variables_snapshot = models.JSONField('Значения переменных', default=dict)
    result = models.FloatField('Результат', null=True, blank=True)
    error = models.CharField('Ошибка расчёта', max_length=300, blank=True)
    created_at = models.DateTimeField('Дата расчёта', auto_now_add=True)

    class Meta:
        verbose_name = 'Результат расчёта'
        verbose_name_plural = 'Результаты расчётов'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.formula_name}: {self.result}'


# ---------------------------------------------------------------------------
# 7. Показатели план/факт
# ---------------------------------------------------------------------------
class Indicator(models.Model):
    """Плановые и фактические показатели отдела за период."""

    class Kind(models.TextChoices):
        REVENUE = 'revenue', 'Выручка'
        COSTS = 'costs', 'Расходы'
        TAX = 'tax', 'Налоги'
        PROFIT = 'profit', 'Прибыль'
        OTHER = 'other', 'Прочее'

    department = models.ForeignKey(
        Department, on_delete=models.CASCADE,
        related_name='indicators', verbose_name='Отдел',
    )
    kind = models.CharField('Тип показателя', max_length=20,
                            choices=Kind.choices, default=Kind.OTHER)
    name = models.CharField('Название показателя', max_length=150)
    period = models.CharField('Период', max_length=20,
                              help_text='Например: 2026-Q4 или 2026-12')
    plan_value = models.DecimalField('План', max_digits=14, decimal_places=2, default=0)
    fact_value = models.DecimalField('Факт', max_digits=14, decimal_places=2, default=0)
    created_at = models.DateTimeField('Добавлен', auto_now_add=True)

    class Meta:
        verbose_name = 'Показатель'
        verbose_name_plural = 'Показатели'
        ordering = ['-period', 'department', 'name']

    def __str__(self):
        return f'{self.name} ({self.period})'

    @property
    def deviation(self):
        """Абсолютное отклонение факта от плана."""
        return self.fact_value - self.plan_value

    @property
    def deviation_percent(self):
        """Относительное отклонение, %."""
        if not self.plan_value:
            return None
        return round((self.fact_value - self.plan_value) / self.plan_value * 100, 2)


# ---------------------------------------------------------------------------
# 8. Отчёты
# ---------------------------------------------------------------------------
class Report(models.Model):
    """Сформированный отчёт о прибыльности (файл .docx/.xlsx)."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Черновик'
        READY = 'ready', 'Готов'
        ARCHIVED = 'archived', 'Архив'

    title = models.CharField('Название отчёта', max_length=200)
    period_start = models.DateField('Начало периода')
    period_end = models.DateField('Конец периода')
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='reports', verbose_name='Автор',
    )
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='reports', verbose_name='Отдел',
    )
    status = models.CharField('Статус', max_length=20,
                              choices=Status.choices, default=Status.DRAFT)
    file = models.FileField('Файл отчёта', upload_to='reports/%Y/%m/', blank=True)
    comment = models.TextField('Комментарий', blank=True)
    created_at = models.DateTimeField('Создан', auto_now_add=True)

    class Meta:
        verbose_name = 'Отчёт'
        verbose_name_plural = 'Отчёты'
        ordering = ['-created_at']

    def __str__(self):
        return self.title


# ---------------------------------------------------------------------------
# 9. Файлы пользователей
# ---------------------------------------------------------------------------
class UploadedFile(models.Model):
    """Файл, загруженный пользователем (доступ к файловой системе)."""
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='files', verbose_name='Владелец',
    )
    file = models.FileField('Файл', upload_to='uploads/%Y/%m/')
    original_name = models.CharField('Исходное имя', max_length=255)
    size = models.PositiveIntegerField('Размер, байт', default=0)
    content_type = models.CharField('MIME-тип', max_length=100, blank=True)
    description = models.CharField('Описание', max_length=300, blank=True)
    uploaded_at = models.DateTimeField('Загружен', auto_now_add=True)

    class Meta:
        verbose_name = 'Загруженный файл'
        verbose_name_plural = 'Загруженные файлы'
        ordering = ['-uploaded_at']

    def __str__(self):
        return self.original_name

    @property
    def size_kb(self):
        return round(self.size / 1024, 1)


# ---------------------------------------------------------------------------
# 10. Обратная связь
# ---------------------------------------------------------------------------
class FeedbackMessage(models.Model):
    """Обращение через форму обратной связи на странице «Контакты»."""

    class Status(models.TextChoices):
        NEW = 'new', 'Новое'
        IN_PROGRESS = 'in_progress', 'В работе'
        CLOSED = 'closed', 'Закрыто'

    name = models.CharField('Имя отправителя', max_length=150)
    email = models.EmailField('E-mail')
    subject = models.CharField('Тема', max_length=200)
    message = models.TextField('Сообщение')
    status = models.CharField('Статус', max_length=20,
                              choices=Status.choices, default=Status.NEW)
    answer = models.TextField('Ответ администратора', blank=True)
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='processed_feedback',
        verbose_name='Обработал',
    )
    created_at = models.DateTimeField('Отправлено', auto_now_add=True)

    class Meta:
        verbose_name = 'Обращение'
        verbose_name_plural = 'Обращения обратной связи'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.subject} ({self.email})'


# ---------------------------------------------------------------------------
# 11. Категории статей
# ---------------------------------------------------------------------------
class Category(models.Model):
    """Категория статей публичной части сайта."""
    name = models.CharField('Название', max_length=100, unique=True)
    slug = models.SlugField('Слаг', max_length=120, unique=True, allow_unicode=True)
    description = models.TextField('Описание', blank=True)

    class Meta:
        verbose_name = 'Категория статей'
        verbose_name_plural = 'Категории статей'
        ordering = ['name']

    def __str__(self):
        return self.name


# ---------------------------------------------------------------------------
# 12. Статьи
# ---------------------------------------------------------------------------
class Article(models.Model):
    """Статья: аналитика, новости, методические материалы."""
    title = models.CharField('Заголовок', max_length=200)
    slug = models.SlugField('Слаг', max_length=220, unique=True, allow_unicode=True)
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE,
        related_name='articles', verbose_name='Категория',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name='articles', verbose_name='Автор',
    )
    excerpt = models.TextField('Краткое описание', blank=True)
    body = models.TextField('Текст статьи')
    is_published = models.BooleanField('Опубликовано', default=True)
    created_at = models.DateTimeField('Создана', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлена', auto_now=True)

    class Meta:
        verbose_name = 'Статья'
        verbose_name_plural = 'Статьи'
        ordering = ['-created_at']

    def __str__(self):
        return self.title


# ---------------------------------------------------------------------------
# 13. Журнал действий
# ---------------------------------------------------------------------------
class AuditLog(models.Model):
    """Журнал действий пользователей для панели администратора."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name='audit_entries', verbose_name='Пользователь',
    )
    action = models.CharField('Действие', max_length=100)
    object_type = models.CharField('Тип объекта', max_length=100, blank=True)
    object_id = models.CharField('ID объекта', max_length=50, blank=True)
    details = models.JSONField('Подробности', default=dict)
    ip_address = models.GenericIPAddressField('IP-адрес', null=True, blank=True)
    created_at = models.DateTimeField('Дата', auto_now_add=True)

    class Meta:
        verbose_name = 'Запись журнала'
        verbose_name_plural = 'Журнал действий'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.action} — {self.created_at:%d.m.Y H:i}'

    @classmethod
    def log(cls, user, action, obj=None, details=None, ip=None):
        """Удобная регистрация события: AuditLog.log(request.user, 'create', formula)."""
        return cls.objects.create(
            user=user if getattr(user, 'is_authenticated', False) else None,
            action=action,
            object_type=obj.__class__.__name__ if obj is not None else '',
            object_id=str(obj.pk) if obj is not None else '',
            details=details or {},
            ip_address=ip,
        )


# ---------------------------------------------------------------------------
# 14. Уведомления
# ---------------------------------------------------------------------------
class Notification(models.Model):
    """Уведомление пользователя в личном кабинете."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='notifications', verbose_name='Получатель',
    )
    title = models.CharField('Заголовок', max_length=200)
    message = models.TextField('Сообщение', blank=True)
    link = models.CharField('Ссылка', max_length=300, blank=True)
    is_read = models.BooleanField('Прочитано', default=False)
    created_at = models.DateTimeField('Создано', auto_now_add=True)

    class Meta:
        verbose_name = 'Уведомление'
        verbose_name_plural = 'Уведомления'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def mark_as_read(self):
        if not self.is_read:
            self.is_read = True
            self.save(update_fields=['is_read'])