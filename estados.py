from __future__ import annotations

from abc import ABC, abstractmethod

from contratos import (
    ErrorBiblioteca,
    LimiteAccesosError,
    Registro,
    TipoRegistro,
)


class EstadoPrestamo(ABC):
    nombre = "Abstracto"

    def __init__(self, registros: tuple[Registro, ...], capacidad: int):
        self.registros = registros
        self.capacidad = capacidad

    @abstractmethod
    def prestar(self, anterior: Registro | None) -> TipoRegistro:
        raise NotImplementedError

    @abstractmethod
    def devolver(self, anterior: Registro | None) -> None:
        raise NotImplementedError

    @abstractmethod
    def reservar(self, anterior: Registro | None) -> TipoRegistro:
        raise NotImplementedError

    def __str__(self) -> str:
        return self.nombre

    def _prestamos_activos(self) -> int:
        return sum(registro.tipo == "prestado" for registro in self.registros)

    def _verificar_cupo(self) -> None:
        if self._prestamos_activos() >= self.capacidad:
            raise LimiteAccesosError("No hay copias disponibles para este ítem.")

    def _verificar_sin_asignacion(self, anterior: Registro | None) -> None:
        if anterior is not None:
            raise ErrorBiblioteca("El usuario ya tiene una asignación para este ítem.")


class Disponible(EstadoPrestamo):
    nombre = "Disponible"

    def prestar(self, anterior: Registro | None) -> TipoRegistro:
        self._verificar_sin_asignacion(anterior)
        self._verificar_cupo()
        return "prestado"

    def devolver(self, anterior: Registro | None) -> None:
        raise ErrorBiblioteca("El usuario no tiene este ítem prestado.")

    def reservar(self, anterior: Registro | None) -> TipoRegistro:
        self._verificar_sin_asignacion(anterior)
        return "reservado"


class Prestado(EstadoPrestamo):
    nombre = "Prestado"

    def prestar(self, anterior: Registro | None) -> TipoRegistro:
        self._verificar_sin_asignacion(anterior)
        self._verificar_cupo()
        return "prestado"

    def devolver(self, anterior: Registro | None) -> None:
        if anterior is None or anterior.tipo != "prestado":
            raise ErrorBiblioteca("El usuario no tiene este ítem prestado.")

    def reservar(self, anterior: Registro | None) -> TipoRegistro:
        self._verificar_sin_asignacion(anterior)
        return "reservado"


class Reservado(EstadoPrestamo):
    nombre = "Reservado"

    def prestar(self, anterior: Registro | None) -> TipoRegistro:
        if anterior is None or anterior.tipo != "reservado":
            raise ErrorBiblioteca("El ítem está reservado para otro usuario.")
        self._verificar_cupo()
        return "prestado"

    def devolver(self, anterior: Registro | None) -> None:
        if anterior is None or anterior.tipo != "prestado":
            raise ErrorBiblioteca("El usuario no tiene este ítem prestado.")

    def reservar(self, anterior: Registro | None) -> TipoRegistro:
        self._verificar_sin_asignacion(anterior)
        raise ErrorBiblioteca("Este ítem ya tiene una reserva.")


def estado_actual(registros: tuple[Registro, ...], capacidad: int) -> EstadoPrestamo:
    if capacidad == 0:
        return Disponible(registros, capacidad)
    if any(registro.tipo == "reservado" for registro in registros):
        return Reservado(registros, capacidad)
    if sum(registro.tipo == "prestado" for registro in registros) >= capacidad:
        return Prestado(registros, capacidad)
    return Disponible(registros, capacidad)
