from abc import ABC, abstractmethod
import threading


class Observador(ABC):

    @abstractmethod
    def update(self, item):
        pass


class Usuario(Observador):

    def __init__(self, id_usuario, nombre):
        self.id_usuario = id_usuario
        self.nombre = nombre
        self.notificaciones = []
        self._lock = threading.Lock()

    def update(self, item):
        mensaje = f"{self.nombre}: '{item.titulo}' está disponible."

        with self._lock:
            self.notificaciones.append(mensaje)
            print(mensaje)