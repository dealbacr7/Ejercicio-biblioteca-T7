from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from catalogo import ItemPrestamo


Accion = Literal["prestar", "devolver", "reservar"]
TipoRegistro = Literal["prestado", "reservado"]


class ErrorBiblioteca(Exception):
    """La operación solicitada no puede realizarse."""


class PrestamoNoPermitidoError(ErrorBiblioteca):
    """El material solo se puede consultar en sala."""


class LimiteAccesosError(ErrorBiblioteca):
    """El ítem no tiene plazas disponibles para la operación."""


@dataclass(frozen=True)
class Registro:
    usuario_id: str
    tipo: TipoRegistro
    vence: str | None = None


@dataclass(frozen=True)
class Cambio:
    codigo: str
    usuario_id: str
    anterior: Registro | None
    revision_anterior: int
    revision: int
    quedo_disponible: bool


class Observador(ABC):
    @abstractmethod
    def update(self, item: ItemPrestamo) -> None:
        """Recibe el aviso de que se ha liberado una plaza."""