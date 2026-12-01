"""Pruebas unitarias para el módulo de utilidades numéricas."""

import pytest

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


def test_is_zero() -> None:
    assert is_zero(0.0)
    assert is_zero(1e-10)
    assert is_zero(-1e-10)
    assert not is_zero(1e-8)
    assert not is_zero(-1e-8)


def test_is_positive() -> None:
    assert is_positive(1.0)
    assert is_positive(1e-8)
    assert not is_positive(1e-10)
    assert not is_positive(0.0)
    assert not is_positive(-1.0)


def test_is_negative() -> None:
    assert is_negative(-1.0)
    assert is_negative(-1e-8)
    assert not is_negative(-1e-10)
    assert not is_negative(0.0)
    assert not is_negative(1.0)


def test_is_non_negative() -> None:
    assert is_non_negative(1.0)
    assert is_non_negative(0.0)
    assert is_non_negative(-1e-10)
    assert not is_non_negative(-1e-8)


def test_is_non_positive() -> None:
    assert is_non_positive(-1.0)
    assert is_non_positive(0.0)
    assert is_non_positive(1e-10)
    assert not is_non_positive(1e-8)


def test_almost_equal() -> None:
    assert almost_equal(1.0, 1.0)
    assert almost_equal(1.0, 1.0 + 1e-10)
    assert not almost_equal(1.0, 1.0 + 1e-7)


def test_to_fraction_str() -> None:
    assert to_fraction_str(0.0) == "0"
    assert to_fraction_str(5.0) == "5"
    assert to_fraction_str(-3.0) == "-3"
    assert to_fraction_str(0.5) == "1/2"
    assert to_fraction_str(-0.75) == "-3/4"
    assert to_fraction_str(1.5) == "3/2"
    assert to_fraction_str(0.3333333333333333) == "1/3"
