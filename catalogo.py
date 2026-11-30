from __future__ import annotations

import threading
from abc import ABC, abstractmethod

from configuracion import Configuracion
from contratos import (
    Cambio,
    PrestamoNoPermitidoError,
)
from gestor_bd import GestorBD
from estados import estado_actual


class ItemPrestamo(ABC):
    capacidad_prestamo = 1

    def __init__(self, titulo: str, codigo: str):
        self.titulo = titulo
        self.codigo = codigo
        self.observadores = []
        self.lock_observadores = threading.Lock()
        self.lock = threading.RLock()
        self._gestor = GestorBD()
        self._gestor.registrar_item(codigo, self.capacidad_prestamo)

    @property
    @abstractmethod
    def tipo_item(self) -> str:
        raise NotImplementedError

    @property
    def estado(self):
        registros = self._gestor.leer_registros(self.codigo)
        return estado_actual(registros, self.capacidad_prestamo)

    def mostrar_informacion(self) -> str:
        return f"Tipo: {self.tipo_item} | Título: {self.titulo} | Código: {self.codigo}"

    @staticmethod
    def _id_usuario(usuario) -> str:
        identificador = getattr(usuario, "id_usuario", usuario)
        return str(identificador)

    def _aplicar(self, accion: str, usuario) -> Cambio:
        if self.capacidad_prestamo == 0:
            raise PrestamoNoPermitidoError(
                f"'{self.titulo}' solo se puede consultar dentro de la biblioteca."
            )
        with self.lock:
            cambio = self._gestor.aplicar(
                self.codigo, self._id_usuario(usuario), accion
            )
        if cambio.quedo_disponible:
            self.notificar()
        return cambio

    def prestar(self, usuario) -> Cambio:
        return self._aplicar("prestar", usuario)

    def devolver(self, usuario) -> Cambio:
        return self._aplicar("devolver", usuario)

    def reservar(self, usuario) -> Cambio:
        return self._aplicar("reservar", usuario)

    def deshacer(self, cambio: Cambio) -> None:
        with self.lock:
            quedo_disponible = self._gestor.deshacer(cambio)
        if quedo_disponible:
            self.notificar()

    def suscribir(self, usuario) -> None:
        with self.lock_observadores:
            if usuario not in self.observadores:
                self.observadores.append(usuario)

    def desuscribir(self, usuario) -> None:
        with self.lock_observadores:
            if usuario in self.observadores:
                self.observadores.remove(usuario)

    def notificar(self) -> None:
        with self.lock_observadores:
            observadores = tuple(self.observadores)
        for usuario in observadores:
            usuario.update(self)


class LibroFisico(ItemPrestamo):
    @property
    def tipo_item(self) -> str:
        return "Libro físico"


class Revista(ItemPrestamo):
    @property
    def tipo_item(self) -> str:
        return "Revista"


class MaterialConsulta(ItemPrestamo):
    capacidad_prestamo = 0

    @property
    def tipo_item(self) -> str:
        return "Material de consulta"

    def consultar_en_sala(self, usuario) -> int:
        return self._gestor.registrar_consulta(
            self.codigo, self._id_usuario(usuario)
        )


class LibroOnline(ItemPrestamo):
    MAX_ACCESOS = 5

    @property
    def capacidad_prestamo(self) -> int:
        return min(self.MAX_ACCESOS, Configuracion().copias_online)

    @property
    def tipo_item(self) -> str:
        return "Libro online"

    def esta_completo(self) -> bool:
        registros = self._gestor.leer_registros(self.codigo)
        return (
            sum(registro.tipo == "prestado" for registro in registros)
            >= self.capacidad_prestamo
        )


class CreadorItem(ABC):
    @abstractmethod
    def crear_item(self, titulo: str, codigo: str) -> ItemPrestamo:
        raise NotImplementedError


class CreadorLibroFisico(CreadorItem):
    def crear_item(self, titulo: str, codigo: str) -> LibroFisico:
        return LibroFisico(titulo, codigo)


class CreadorRevista(CreadorItem):
    def crear_item(self, titulo: str, codigo: str) -> Revista:
        return Revista(titulo, codigo)


class CreadorConsulta(CreadorItem):
    def crear_item(self, titulo: str, codigo: str) -> MaterialConsulta:
        return MaterialConsulta(titulo, codigo)


class CreadorOnline(CreadorItem):
    def crear_item(self, titulo: str, codigo: str) -> LibroOnline:
        return LibroOnline(titulo, codigo)
