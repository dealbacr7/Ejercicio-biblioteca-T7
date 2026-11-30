from __future__ import annotations

import threading
from abc import ABC, abstractmethod

from catalogo import ItemPrestamo
from contratos import Cambio


class Comando(ABC):
    def __init__(self, item: ItemPrestamo, usuario):
        self.item = item
        self.usuario = usuario
        self._cambio: Cambio | None = None

    def ejecutar(self) -> None:
        self._cambio = self._accion()

    def deshacer(self) -> None:
        if self._cambio is None:
            raise RuntimeError("No se puede deshacer un comando no ejecutado.")
        self.item.deshacer(self._cambio)
        self._cambio = None

    @abstractmethod
    def _accion(self) -> Cambio:
        raise NotImplementedError

    def __str__(self) -> str:
        nombre = getattr(self.usuario, "nombre", str(self.usuario))
        return f"{type(self).__name__}({self.item.titulo}, {nombre})"


class PrestarCommand(Comando):
    def _accion(self) -> Cambio:
        return self.item.prestar(self.usuario)


class DevolverCommand(Comando):
    def _accion(self) -> Cambio:
        return self.item.devolver(self.usuario)


class ReservarCommand(Comando):
    def _accion(self) -> Cambio:
        return self.item.reservar(self.usuario)


class TerminalBiblioteca:
    def __init__(self):
        self._historial: list[Comando] = []
        self._lock = threading.Lock()

    def ejecutar(self, comando: Comando) -> bool:
        comando.ejecutar()
        with self._lock:
            self._historial.append(comando)
        return True

    def deshacer(self) -> None:
        with self._lock:
            if not self._historial:
                return
            comando = self._historial[-1]
            comando.deshacer()
            self._historial.pop()
