"""Безопасное вычисление арифметических выражений."""
import ast
import math
import operator

BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}
FUNCTIONS = {'abs': abs, 'min': min, 'max': max, 'round': round}


class FormulaError(ValueError):
    pass


def _eval(node, variables):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in variables:
            return variables[node.id]
        raise FormulaError(f'Неизвестная переменная: {node.id}')
    if isinstance(node, ast.BinOp) and type(node.op) in BIN_OPS:
        left = _eval(node.left, variables)
        right = _eval(node.right, variables)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise FormulaError('Слишком большая степень (максимум 100)')
        return BIN_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY_OPS:
        return UNARY_OPS[type(node.op)](_eval(node.operand, variables))
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id in FUNCTIONS and not node.keywords):
        return FUNCTIONS[node.func.id](*[_eval(a, variables) for a in node.args])
    raise FormulaError('Разрешены только числа, переменные, функции abs/min/max/round '
                       'и операции + - * / // % ** ( )')


def calculate(expression, variables):
    """Вычисляет выражение. Бросает FormulaError с понятным сообщением."""
    try:
        tree = ast.parse(expression, mode='eval')
    except SyntaxError:
        raise FormulaError('Некорректный синтаксис выражения')
    try:
        result = _eval(tree.body, variables)
    except ZeroDivisionError:
        raise FormulaError('Деление на ноль')
    except (TypeError, OverflowError):
        raise FormulaError('Некорректные аргументы операции')
    if not isinstance(result, (int, float)):
        raise FormulaError('Результат не является числом')
    if isinstance(result, float) and not math.isfinite(result):
        raise FormulaError('Результат не является конечным числом')
    return result