"""Módulo de utilidades numéricas y tolerancias para álgebra lineal y programación lineal.

Proporciona funciones para comparaciones seguras de números flotantes evitando
problemas de precisión numérica, y conversión a fracciones exactas.
"""

from fractions import Fraction
import math

# Tolerancia numérica global recomendada para programación lineal
EPSILON: float = 1e-9


def is_zero(val: float, eps: float = EPSILON) -> bool:
    """Verifica si un valor flotante es numéricamente igual a cero dentro de una tolerancia.

    Args:
        val: Valor flotante a evaluar.
        eps: Tolerancia absoluta de comparación. Por defecto 1e-9.

    Returns:
        True si el valor absoluto es menor o igual a eps, False en caso contrario.
    """
    return abs(val) <= eps


def is_positive(val: float, eps: float = EPSILON) -> bool:
    """Verifica si un valor flotante es estrictamente positivo (> eps).

    Args:
        val: Valor flotante a evaluar.
        eps: Tolerancia absoluta de comparación. Por defecto 1e-9.

    Returns:
        True si val > eps, False en caso contrario.
    """
    return val > eps


def is_negative(val: float, eps: float = EPSILON) -> bool:
    """Verifica si un valor flotante es estrictamente negativo (< -eps).

    Args:
        val: Valor flotante a evaluar.
        eps: Tolerancia absoluta de comparación. Por defecto 1e-9.

    Returns:
        True si val < -eps, False en caso contrario.
    """
    return val < -eps


def is_non_negative(val: float, eps: float = EPSILON) -> bool:
    """Verifica si un valor flotante es no negativo (>= -eps).

    Args:
        val: Valor flotante a evaluar.
        eps: Tolerancia absoluta de comparación. Por defecto 1e-9.

    Returns:
        True si val >= -eps, False en caso contrario.
    """
    return val >= -eps


def is_non_positive(val: float, eps: float = EPSILON) -> bool:
    """Verifica si un valor flotante es no positivo (<= eps).

    Args:
        val: Valor flotante a evaluar.
        eps: Tolerancia absoluta de comparación. Por defecto 1e-9.

    Returns:
        True si val <= eps, False en caso contrario.
    """
    return val <= eps


def almost_equal(a: float, b: float, eps: float = EPSILON) -> bool:
    """Verifica si dos números flotantes son aproximadamente iguales.

    Args:
        a: Primer valor flotante.
        b: Segundo valor flotante.
        eps: Tolerancia absoluta de comparación. Por defecto 1e-9.

    Returns:
        True si |a - b| <= eps, False en caso contrario.
    """
    return abs(a - b) <= eps


def to_fraction_str(val: float, max_denominator: int = 10000, eps: float = EPSILON) -> str:
    """Convierte un número flotante a su representación fraccionaria exacta o simplificada.

    Args:
        val: Valor flotante a convertir.
        max_denominator: Denominador máximo para aproximación fraccionaria.
        eps: Tolerancia para considerar si el valor ya es entero.

    Returns:
        Cadena con la representación entera o fraccionaria (ej. "3", "-1/2", "7/4").
    """
    if is_zero(val, eps):
        return "0"

    # Si es prácticamente un número entero
    rounded = round(val)
    if almost_equal(val, rounded, eps):
        return str(rounded)

    frac = Fraction(val).limit_denominator(max_denominator)
    if frac.denominator == 1:
        return str(frac.numerator)
    return f"{frac.numerator}/{frac.denominator}"
