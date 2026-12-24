"""Наполнение БД демонстрационными данными предприятия."""
from datetime import date

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from monitoring.calculations import calculate
from monitoring.models import (
    Article, AuditLog, CalculationResult, Category, Department,
    FeedbackMessage, Formula, Indicator, Notification, Report,
)

User = get_user_model()


class Command(BaseCommand):
    help = 'Создаёт демо-отделы, сотрудников, формулы, показатели и статьи'

    def handle(self, *args, **options):
        # --- Отделы ---
        fin, _ = Department.objects.get_or_create(
            code='FIN', defaults={'name': 'Финансовый отдел',
                                  'description': 'Учёт выручки, расходов и налогов.'})
        sales, _ = Department.objects.get_or_create(
            code='SALES', defaults={'name': 'Отдел продаж',
                                    'description': 'Реализация продукции и работа с клиентами.'})

        # --- Сотрудники (учётные данные для Введения ВКР) ---
        spec = [
            ('admin', 'Admin#2026!', User.Role.ADMIN, 'Иван', 'Петров', fin, 'Администратор системы'),
            ('director', 'Director#2026!', User.Role.DIRECTOR, 'Ольга', 'Смирнова', fin, 'Директор'),
            ('manager', 'Manager#2026!', User.Role.MANAGER, 'Алексей', 'Кузнецов', sales, 'Менеджер'),
        ]
        users = {}
        for username, password, role, first, last, dept, position in spec:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={'role': role, 'first_name': first, 'last_name': last,
                          'email': f'{username}@example.com'},
            )
            if created:
                user.set_password(password)
                user.save()
            user.profile.department = dept
            user.profile.position = position
            user.profile.save()
            users[username] = user
        fin.head = users['director']
        fin.save()

        # --- Формулы и переменные ---
        formulas = [
            ('Чистая прибыль', 'revenue - costs - tax',
             {'revenue': 1500000, 'costs': 900000, 'tax': 90000},
             'Прибыль после уплаты налогов.'),
            ('Рентабельность продаж, %', 'round((revenue - costs) / revenue * 100, 2)',
             {'revenue': 1500000, 'costs': 900000},
             'Доля прибыли в выручке, expressed в процентах.'),
            ('Валовая маржа', 'revenue - variable_costs',
             {'revenue': 1500000, 'variable_costs': 650000},
             'Разница между выручкой и переменными расходами.'),
        ]
        for name, expr, variables, desc in formulas:
            formula, created = Formula.objects.get_or_create(
                name=name,
                defaults={'expression': expr, 'description': desc,
                          'author': users['manager'], 'department': fin},
            )
            if created:
                formula.set_variables(variables)
            value = calculate(formula.expression, formula.variables)
            CalculationResult.objects.get_or_create(
                formula=formula, user=formula.author,
                defaults={'formula_name': formula.name,
                          'expression': formula.expression,
                          'variables_snapshot': formula.variables,
                          'result': value},
            )

        # --- Показатели план/факт ---
        indicators = [
            (fin, Indicator.Kind.REVENUE, 'Выручка', '2026-Q4', 1500000, 1620000),
            (fin, Indicator.Kind.COSTS, 'Операционные расходы', '2026-Q4', 900000, 870000),
            (fin, Indicator.Kind.TAX, 'Налоги', '2026-Q4', 90000, 96000),
            (sales, Indicator.Kind.PROFIT, 'Прибыль отдела продаж', '2026-Q4', 400000, 455000),
        ]
        for dept, kind, name, period, plan, fact in indicators:
            Indicator.objects.get_or_create(
                department=dept, name=name, period=period,
                defaults={'kind': kind, 'plan_value': plan, 'fact_value': fact},
            )

        # --- Отчёт ---
        Report.objects.get_or_create(
            title='Отчёт о прибыльности за IV квартал 2026',
            defaults={'period_start': date(2026, 10, 1), 'period_end': date(2026, 12, 31),
                      'author': users['director'], 'department': fin,
                      'status': Report.Status.READY,
                      'comment': 'План по выручке перевыполнен на 8%.'},
        )

        # --- Статьи ---
        cat, _ = Category.objects.get_or_create(
            slug='analitika', defaults={'name': 'Аналитика',
                                        'description': 'Материалы о финансовом анализе.'})
        articles = [
            ('chto-takoe-rentabelnost', 'Что такое рентабельность продаж',
             'Рентабельность продаж показывает, сколько прибыли приходится на каждый рубль выручки.',
             'Рентабельность продаж рассчитывается как отношение прибыли к выручке, умноженное на 100%. '
             'Показатель позволяет сравнивать эффективность разных периодов и подразделений. '
             'Снижение рентабельности при росте выручки сигнализирует об опережающем росте расходов.'),
            ('plan-fakt-analiz', 'План-факт анализ: с чего начать',
             'Отклонение факта от плана — основной сигнал для управленческих решений.',
             'План-факт анализ начинается с фиксации плановых значений показателей на период. '
             'Далее фактические данные сопоставляются с планом, вычисляется абсолютное и относительное отклонение. '
             'Существенные отклонения требуют выяснения причин и корректирующих действий.'),
        ]
        for slug, title, excerpt, body in articles:
            Article.objects.get_or_create(
                slug=slug,
                defaults={'title': title, 'category': cat, 'author': users['admin'],
                          'excerpt': excerpt, 'body': body, 'is_published': True},
            )

        # --- Обратная связь, уведомления, журнал ---
        FeedbackMessage.objects.get_or_create(
            email='client@example.com', subject='Вопрос по внедрению',
            defaults={'name': 'Алексей Смирнов',
                      'message': 'Подскажите, можно ли учитывать несколько отделов отдельно?'},
        )
        Notification.objects.get_or_create(
            user=users['manager'], title='Добро пожаловать в Spirit Business Control',
            defaults={'message': 'Добавьте первую формулу расчёта на странице «Формулы».'},
        )
        AuditLog.objects.create(
            user=users['admin'], action='seed_demo', object_type='database',
            details={'source': 'management command'},
        )

        self.stdout.write(self.style.SUCCESS('Демо-данные успешно загружены'))