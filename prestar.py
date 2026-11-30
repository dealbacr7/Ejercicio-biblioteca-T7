# Integrante 3 - Lógica del préstamo: State + Command
from __future__ import annotations

import threading
from abc import ABC, abstractmethod


class OperacionNoPermitida(Exception):
    pass


# ---------------- STATE ----------------

class EstadoPrestamo(ABC):
    nombre = "Abstracto"

    @abstractmethod
    def prestar(self, item, usuario): ...

    @abstractmethod
    def devolver(self, item, usuario): ...

    @abstractmethod
    def reservar(self, item, usuario): ...

    def __str__(self):
        return self.nombre


class Disponible(EstadoPrestamo):
    nombre = "Disponible"

    def prestar(self, item, usuario):
        item.usuario_actual = usuario
        item.cambiar_estado(Prestado())

    def devolver(self, item, usuario):
        raise OperacionNoPermitida(f"'{item.nombre}' no está prestado.")

    def reservar(self, item, usuario):
        item.reservado_por = usuario
        item.cambiar_estado(Reservado())


class Prestado(EstadoPrestamo):
    nombre = "Prestado"

    def prestar(self, item, usuario):
        raise OperacionNoPermitida(f"'{item.nombre}' ya está prestado a {item.usuario_actual}.")

    def devolver(self, item, usuario):
        if usuario != item.usuario_actual:
            raise OperacionNoPermitida(f"{usuario} no tiene prestado '{item.nombre}'.")
        item.usuario_actual = None
        # Si alguien lo reservó mientras estaba prestado, queda reservado para él
        if item.reservado_por:
            item.cambiar_estado(Reservado())
        else:
            item.cambiar_estado(Disponible())

    def reservar(self, item, usuario):
        if item.reservado_por:
            raise OperacionNoPermitida(f"'{item.nombre}' ya está reservado por {item.reservado_por}.")
        if usuario == item.usuario_actual:
            raise OperacionNoPermitida(f"{usuario} ya tiene '{item.nombre}'.")
        # Sigue prestado; la reserva se aplica al devolverlo
        item.reservado_por = usuario


class Reservado(EstadoPrestamo):
    nombre = "Reservado"

    def prestar(self, item, usuario):
        if usuario != item.reservado_por:
            raise OperacionNoPermitida(f"'{item.nombre}' está reservado para {item.reservado_por}.")
        item.reservado_por = None
        item.usuario_actual = usuario
        item.cambiar_estado(Prestado())

    def devolver(self, item, usuario):
        raise OperacionNoPermitida(f"'{item.nombre}' no está prestado.")

    def reservar(self, item, usuario):
        raise OperacionNoPermitida(f"'{item.nombre}' ya está reservado por {item.reservado_por}.")


# ---------------- ÍTEM SIMULADO ----------------
# Se sustituye por el ItemPrestamo real del integrante 2 al integrar

class ItemMock:
    def __init__(self, nombre):
        self.nombre = nombre
        self.estado = Disponible()
        self.usuario_actual = None
        self.reservado_por = None
        self.lock = threading.RLock()  # un lock por ítem

    def cambiar_estado(self, nuevo):
        print(f"      [{self.nombre}] {self.estado} -> {nuevo}")
        self.estado = nuevo
        # Aquí irá la llamada al Observer: if isinstance(nuevo, Disponible): self.notificar()

    # El ítem delega cada acción en su estado actual
    def prestar(self, usuario): self.estado.prestar(self, usuario)
    def devolver(self, usuario): self.estado.devolver(self, usuario)
    def reservar(self, usuario): self.estado.reservar(self, usuario)

    # Copia del estado para poder deshacer (Command + Memento)
    def guardar_snapshot(self):
        return {"estado": self.estado, "usuario_actual": self.usuario_actual,
                "reservado_por": self.reservado_por}

    def restaurar_snapshot(self, s):
        self.usuario_actual = s["usuario_actual"]
        self.reservado_por = s["reservado_por"]
        self.cambiar_estado(s["estado"])


# ---------------- COMMAND ----------------

class Comando(ABC):
    def __init__(self, item, usuario):
        self.item = item  # receptor
        self.usuario = usuario
        self._snapshot = None

    def ejecutar(self):
        # Con el lock, comprobar y cambiar el estado es atómico entre hilos
        with self.item.lock:
            self._snapshot = self.item.guardar_snapshot()
            self._accion()

    def deshacer(self):
        if self._snapshot is None:
            return
        with self.item.lock:
            self.item.restaurar_snapshot(self._snapshot)

    @abstractmethod
    def _accion(self): ...

    def __str__(self):
        return f"{type(self).__name__}({self.item.nombre}, {self.usuario})"


class PrestarCommand(Comando):
    def _accion(self): self.item.prestar(self.usuario)


class DevolverCommand(Comando):
    def _accion(self): self.item.devolver(self.usuario)


class ReservarCommand(Comando):
    def _accion(self): self.item.reservar(self.usuario)


# Invocador
class TerminalBiblioteca:
    def __init__(self):
        self._historial = []
        self._lock = threading.Lock()

    def ejecutar(self, comando):
        try:
            comando.ejecutar()
        except OperacionNoPermitida as e:
            print(f"   ✗ {comando}: {e}")
            return False
        with self._lock:
            self._historial.append(comando)
        print(f"   ✓ {comando}")
        return True

    def deshacer(self):
        with self._lock:
            if not self._historial:
                print("   (nada que deshacer)")
                return
            comando = self._historial.pop()
        print(f"   ↶ Deshaciendo {comando}")
        comando.deshacer()


# ---------------- PRUEBAS ----------------

if __name__ == "__main__":
    libro = ItemMock("El Quijote")
    terminal = TerminalBiblioteca()

    print("\n--- Flujo normal ---")
    terminal.ejecutar(PrestarCommand(libro, "Ana"))
    terminal.ejecutar(PrestarCommand(libro, "Luis"))   # falla: ya prestado
    terminal.ejecutar(ReservarCommand(libro, "Luis"))
    terminal.ejecutar(DevolverCommand(libro, "Ana"))   # pasa a Reservado para Luis
    terminal.ejecutar(PrestarCommand(libro, "Marta"))  # falla: reservado para Luis
    terminal.ejecutar(PrestarCommand(libro, "Luis"))

    print("\n--- Deshacer ---")
    terminal.deshacer()
    print(f"   Estado final: {libro.estado}, reservado por {libro.reservado_por}")

    print("\n--- Concurrencia: 5 hilos piden el mismo libro ---")
    libro2 = ItemMock("Cien años de soledad")
    hilos = [threading.Thread(target=terminal.ejecutar,
                              args=(PrestarCommand(libro2, f"Usuario{i}"),))
             for i in range(5)]
    for h in hilos: h.start()
    for h in hilos: h.join()
    print(f"   Lo tiene: {libro2.usuario_actual}")