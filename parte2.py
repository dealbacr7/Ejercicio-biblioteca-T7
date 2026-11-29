
from abc import ABC, abstractmethod
import threading


# =====================================================
# EXCEPCIONES
# =====================================================

class PrestamoNoPermitidoError(Exception):
    """Se produce cuando un material no puede prestarse."""
    pass


class LimiteAccesosError(Exception):
    """Se produce cuando no quedan accesos online disponibles."""
    pass


# =====================================================
# 1. PRODUCTO ABSTRACTO: ItemPrestamo
# =====================================================

class ItemPrestamo(ABC):

    def __init__(self, titulo, codigo):
        self.titulo = titulo
        self.codigo = codigo

        # Atributos para la integración con State
        self.estado = None

        # Atributos para Observer
        self.observadores = []
        self.lock_observadores = threading.Lock()

        # Lock individual para operaciones sobre cada ítem
        self.lock = threading.Lock()

    @property
    @abstractmethod
    def tipo_item(self):
        """Devuelve el tipo de material."""
        pass

    def mostrar_informacion(self):
        return (
            f"Tipo: {self.tipo_item} | "
            f"Título: {self.titulo} | "
            f"Código: {self.codigo}"
        )

    # -------------------------------------------------
    # MÉTODOS PARA INTEGRACIÓN CON STATE
    # -------------------------------------------------

    def cambiar_estado(self, nuevo_estado):
        with self.lock:
            self.estado = nuevo_estado

    def prestar(self, usuario=None):
        if self.estado is None:
            raise RuntimeError("El ítem todavía no tiene un estado asignado.")

        return self.estado.prestar(self)

    def devolver(self, usuario=None):
        if self.estado is None:
            raise RuntimeError("El ítem todavía no tiene un estado asignado.")

        return self.estado.devolver(self)

    def reservar(self, usuario=None):
        if self.estado is None:
            raise RuntimeError("El ítem todavía no tiene un estado asignado.")

        return self.estado.reservar(self)

    # -------------------------------------------------
    # MÉTODOS PARA INTEGRACIÓN CON OBSERVER
    # -------------------------------------------------

    def suscribir(self, usuario):
        with self.lock_observadores:
            if usuario not in self.observadores:
                self.observadores.append(usuario)

    def desuscribir(self, usuario):
        with self.lock_observadores:
            if usuario in self.observadores:
                self.observadores.remove(usuario)

    def notificar(self):
        with self.lock_observadores:
            observadores = self.observadores.copy()

        for usuario in observadores:
            usuario.update(self)


# =====================================================
# 2. PRODUCTOS CONCRETOS
# =====================================================

# -----------------------------------------------------
# LIBRO FÍSICO
# -----------------------------------------------------

class LibroFisico(ItemPrestamo):

    @property
    def tipo_item(self):
        return "Libro físico"


# -----------------------------------------------------
# REVISTA
# -----------------------------------------------------

class Revista(ItemPrestamo):

    @property
    def tipo_item(self):
        return "Revista"


# -----------------------------------------------------
# MATERIAL DE CONSULTA
# -----------------------------------------------------

class MaterialConsulta(ItemPrestamo):

    @property
    def tipo_item(self):
        return "Material de consulta"

    def prestar(self, usuario=None):
        raise PrestamoNoPermitidoError(
            f"'{self.titulo}' no puede salir de la biblioteca. "
            "Solo se permite la consulta en sala."
        )

    def consultar_en_sala(self, usuario):
        print(
            f"{usuario} está consultando "
            f"'{self.titulo}' dentro de la biblioteca."
        )


# -----------------------------------------------------
# LIBRO ONLINE
# -----------------------------------------------------

class LibroOnline(ItemPrestamo):

    MAX_ACCESOS = 5

    def __init__(self, titulo, codigo):
        super().__init__(titulo, codigo)

        # Máximo de cinco usuarios simultáneos
        self.semaforo = threading.Semaphore(self.MAX_ACCESOS)

        # Contador protegido mediante Lock
        self.accesos_ocupados = 0
        self.lock_accesos = threading.Lock()

    @property
    def tipo_item(self):
        return "Libro online"

    def adquirir_acceso(self, timeout=None):
        """
        Intenta conseguir uno de los cinco accesos disponibles.
        """

        if timeout is None:
            conseguido = self.semaforo.acquire()
        else:
            conseguido = self.semaforo.acquire(timeout=timeout)

        if not conseguido:
            raise LimiteAccesosError(
                "No hay accesos disponibles para este libro online."
            )

        with self.lock_accesos:
            self.accesos_ocupados += 1
            print(
                f"Acceso concedido a '{self.titulo}'. "
                f"Usuarios conectados: {self.accesos_ocupados}/5"
            )

        return True

    def liberar_acceso(self):
        """
        Libera un acceso cuando un usuario termina de leer.
        """

        with self.lock_accesos:
            if self.accesos_ocupados <= 0:
                raise RuntimeError("No hay accesos que liberar.")

            self.accesos_ocupados -= 1

            print(
                f"Acceso liberado de '{self.titulo}'. "
                f"Usuarios conectados: {self.accesos_ocupados}/5"
            )

        self.semaforo.release()

    def esta_completo(self):
        """Indica si los cinco accesos están ocupados."""

        with self.lock_accesos:
            return self.accesos_ocupados == self.MAX_ACCESOS


# =====================================================
# 3. CREADOR ABSTRACTO: FACTORY METHOD
# =====================================================

class CreadorItem(ABC):

    @abstractmethod
    def crear_item(self, titulo, codigo):
        """
        Método fábrica.
        Las subclases deciden qué tipo de objeto crear.
        """
        pass


# =====================================================
# 4. CREADORES CONCRETOS
# =====================================================

class CreadorLibroFisico(CreadorItem):

    def crear_item(self, titulo, codigo):
        return LibroFisico(titulo, codigo)


class CreadorRevista(CreadorItem):

    def crear_item(self, titulo, codigo):
        return Revista(titulo, codigo)


class CreadorConsulta(CreadorItem):

    def crear_item(self, titulo, codigo):
        return MaterialConsulta(titulo, codigo)


class CreadorOnline(CreadorItem):

    def crear_item(self, titulo, codigo):
        return LibroOnline(titulo, codigo)


# =====================================================
# 5. PRUEBA DE FUNCIONAMIENTO DE FACTORY METHOD
# =====================================================

if __name__ == "__main__":

    # Creamos los distintos creadores
    creador_libro = CreadorLibroFisico()
    creador_revista = CreadorRevista()
    creador_consulta = CreadorConsulta()
    creador_online = CreadorOnline()

    # Creamos los materiales mediante Factory Method
    libro = creador_libro.crear_item("El Quijote", "L001")
    revista = creador_revista.crear_item("National Geographic", "R001")
    consulta = creador_consulta.crear_item("Enciclopedia", "C001")
    online = creador_online.crear_item("Python desde cero", "O001")

    # Mostramos los materiales
    print("\n--- CATÁLOGO DE LA BIBLIOTECA ---")

    materiales = [libro, revista, consulta, online]

    for material in materiales:
        print(material.mostrar_informacion())

    # Probamos material de consulta
    print("\n--- PRUEBA MATERIAL DE CONSULTA ---")

    try:
        consulta.prestar("Sergio")
    except PrestamoNoPermitidoError as error:
        print(error)

    consulta.consultar_en_sala("Sergio")

    # Probamos los cinco accesos online
    print("\n--- PRUEBA LIBRO ONLINE ---")

    for i in range(5):
        online.adquirir_acceso(timeout=0)

    print("¿Está completo?", online.esta_completo())

    online.liberar_acceso()

    print("¿Está completo después de liberar uno?",
          online.esta_completo())
