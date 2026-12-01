"""Utilidades generales y numéricas."""

from src.utils.numeric import (
    EPSILON,
    almost_equal,
    is_negative,
    is_non_negative,
    is_non_positive,
    is_positive,
    is_zero,
    to_fraction_str,
)

__all__ = [
    "EPSILON",
    "is_zero",
    "is_positive",
    "is_negative",
    "is_non_negative",
    "is_non_positive",
    "almost_equal",
    "to_fraction_str",
]
