"""Jerarquía de excepciones del dominio matemático de resolución gráfica en 2D."""


class SolverDomainError(Exception):
    """Excepción base para todos los errores del dominio matemático y de resolución."""

    def __init__(self, message: str, user_hint: str | None = None) -> None:
        """Inicializa la excepción con un mensaje técnico y una sugerencia pedagógica.

        Args:
            message: Descripción técnica del error.
            user_hint: Sugerencia orientada al usuario/estudiante sobre cómo corregirlo.
        """
        super().__init__(message)
        self.message = message
        self.user_hint = user_hint or "Verifique los parámetros y coeficientes del modelo."


class InvalidProblemError(SolverDomainError):
    """Lanzada cuando la definición del problema de PL en 2D es matemáticamente inválida."""

    def __init__(self, message: str, user_hint: str | None = None) -> None:
        """Inicializa el error de problema inválido.

        Args:
            message: Descripción técnica del error de validación.
            user_hint: Guía práctica para corregir la formulación en 2D.
        """
        super().__init__(
            message,
            user_hint
            or "Revise que el modelo tenga 2 variables y coeficientes numéricos válidos.",
        )


class InfeasibleProblemError(SolverDomainError):
    """Lanzada cuando el problema no posee ninguna solución factible."""

    def __init__(
        self,
        message: str = "El problema no tiene región factible.",
        user_hint: str | None = None,
    ) -> None:
        """Inicializa el error de infactibilidad.

        Args:
            message: Descripción del estado infactible.
            user_hint: Explicación pedagógica sobre restricciones contradictorias.
        """
        super().__init__(
            message,
            user_hint
            or "Las restricciones y signos son contradictorios; la región factible es vacía.",
        )


class UnboundedProblemError(SolverDomainError):
    """Lanzada cuando la función objetivo mejora indefinidamente en la región factible."""

    def __init__(
        self,
        message: str = "El problema es no acotado.",
        user_hint: str | None = None,
    ) -> None:
        """Inicializa el error de problema no acotado.

        Args:
            message: Descripción del estado no acotado.
            user_hint: Explicación pedagógica sobre la dirección de mejora infinita.
        """
        super().__init__(
            message,
            user_hint
            or "La función objetivo puede mejorar indefinidamente sin violar restricciones.",
        )


class NumericalInstabilityError(SolverDomainError):
    """Lanzada cuando se detectan errores numéricos graves en el cálculo geométrico."""

    def __init__(self, message: str, user_hint: str | None = None) -> None:
        """Inicializa el error de inestabilidad numérica.

        Args:
            message: Descripción técnica del problema numérico.
            user_hint: Sugerencia para revisar escalas o coeficientes extremos.
        """
        super().__init__(
            message,
            user_hint
            or "Se detectó inestabilidad numérica durante el cálculo geométrico de intersecciones.",
        )
