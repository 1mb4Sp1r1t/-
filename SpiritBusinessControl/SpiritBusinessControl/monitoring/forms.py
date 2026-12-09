import keyword

from django import forms
from django.contrib.auth.forms import UserCreationForm

from .calculations import FormulaError, calculate
from .models import Formula, User


class FormulaForm(forms.ModelForm):
    variables_text = forms.CharField(
        label='Переменные и значения',
        widget=forms.Textarea(attrs={
            'rows': 5,
            'placeholder': 'revenue = 1500000\ncosts = 900000',
        }),
        help_text='Каждая переменная с новой строки в формате: имя = значение',
    )

    class Meta:
        model = Formula
        fields = ['name', 'expression']
        widgets = {
            'expression': forms.TextInput(attrs={'placeholder': 'revenue - costs'}),
        }

    def clean_variables_text(self):
        variables = {}
        for line in self.cleaned_data['variables_text'].splitlines():
            line = line.strip()
            if not line:
                continue
            if '=' not in line:
                raise forms.ValidationError(
                    f'Строка «{line}» должна иметь формат: имя = значение')
            name, _, raw_value = line.partition('=')
            name, raw_value = name.strip(), raw_value.strip().replace(',', '.')
            if not name.isidentifier() or keyword.iskeyword(name):
                raise forms.ValidationError(f'Некорректное имя переменной: «{name}»')
            try:
                value = float(raw_value)
            except ValueError:
                raise forms.ValidationError(
                    f'Значение переменной «{name}» должно быть числом')
            variables[name] = int(value) if value.is_integer() else value
        if not variables:
            raise forms.ValidationError('Добавьте хотя бы одну переменную')
        return variables

    def clean(self):
        cleaned = super().clean()
        expression = cleaned.get('expression')
        variables = cleaned.get('variables_text')
        if expression and variables:
            try:
                calculate(expression, variables)  # проверка формулы при сохранении
            except FormulaError as e:
                raise forms.ValidationError(f'Ошибка в формуле: {e}')
        return cleaned

    def save(self, commit=True):
        formula = super().save(commit=False)
        formula.variables = self.cleaned_data['variables_text']
        if commit:
            formula.save()
        return formula


class EmployeeCreationForm(UserCreationForm):
    """Регистрация нового сотрудника (доступна администратору)."""

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'role']
        labels = {
            'username': 'Логин',
            'first_name': 'Имя',
            'last_name': 'Фамилия',
            'email': 'E-mail',
        }