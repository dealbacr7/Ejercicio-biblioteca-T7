from threading import Lock


class Configuracion:
    """Configuración global de la biblioteca."""

    __slots__ = ()
    _instancia = None
    _lock_instancia = Lock()

    copias_online = 5
    max_prestamos_usuario = 10
    dias_prestamo = 14

    def __new__(cls):
        if cls._instancia is None:
            with cls._lock_instancia:
                if cls._instancia is None:
                    cls._instancia = super().__new__(cls)
        return cls._instancia