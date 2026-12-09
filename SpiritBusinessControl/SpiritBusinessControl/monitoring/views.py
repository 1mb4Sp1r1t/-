from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .calculations import FormulaError, calculate
from .decorators import role_required
from .forms import EmployeeCreationForm, FormulaForm
from .models import Formula, User


# ---------- Страница 1: авторизация ----------
def login_view(request):
    if request.user.is_authenticated:
        return redirect('formulas')
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        return redirect('formulas')
    return render(request, 'monitoring/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


# ---------- Страница 2: формулы ----------
@login_required
def formula_list(request):
    if request.method == 'POST':
        form = FormulaForm(request.POST)
        if form.is_valid():
            formula = form.save(commit=False)
            formula.author = request.user
            formula.save()
            messages.success(request, f'Формула «{formula.name}» добавлена')
            return redirect('formulas')
    else:
        form = FormulaForm()
    return render(request, 'monitoring/formulas.html', {
        'form': form,
        'formulas': Formula.objects.select_related('author'),
    })


@login_required
@require_POST
def formula_delete(request, pk):
    formula = get_object_or_404(Formula, pk=pk)
    user = request.user
    if (formula.author_id == user.id or user.is_admin or user.is_director):
        formula.delete()
        messages.success(request, 'Формула удалена')
    else:
        messages.error(request, 'Можно удалять только свои формулы')
    return redirect('formulas')


# ---------- Таблица результатов ----------
@login_required
def results(request):
    rows = []
    for formula in Formula.objects.all():
        try:
            value, error = calculate(formula.expression, formula.variables), None
        except FormulaError as e:
            value, error = None, str(e)
        rows.append({
            'formula': formula,
            'variables': ', '.join(f'{k} = {v}' for k, v in formula.variables.items()),
            'result': value,
            'error': error,
        })
    return render(request, 'monitoring/results.html', {'rows': rows})


# ---------- Вкладка «Сотрудники»: администратор и директор ----------
@role_required(User.Role.ADMIN, User.Role.DIRECTOR)
def user_list(request):
    return render(request, 'monitoring/users.html',
                  {'users': User.objects.order_by('username')})


@role_required(User.Role.ADMIN)
def user_create(request):
    if request.method == 'POST':
        form = EmployeeCreationForm(request.POST)
        if form.is_valid():
            employee = form.save()
            messages.success(request, f'Сотрудник {employee.username} зарегистрирован')
            return redirect('users')
    else:
        form = EmployeeCreationForm()
    return render(request, 'monitoring/user_form.html', {'form': form})
