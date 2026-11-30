import sqlite3
from datetime import date, timedelta
from itertools import count
from threading import Lock

from configuracion import Configuracion
from contratos import (
    Accion,
    Cambio,
    ErrorBiblioteca,
    PrestamoNoPermitidoError,
    Registro,
    TipoRegistro,
)
from estados import estado_actual


class GestorBD:
    """Registro central en SQLite, compartido por los hilos del proceso."""

    _instancia = None
    _lock_instancia = Lock()

    def __new__(cls):
        if cls._instancia is None:
            with cls._lock_instancia:
                if cls._instancia is None:
                    instancia = super().__new__(cls)
                    instancia._inicializar()
                    cls._instancia = instancia
        return cls._instancia

    def _inicializar(self):
        self._lock = Lock()
        self._config = Configuracion()
        self._revisiones = count(1)
        self._conexion = sqlite3.connect(":memory:", check_same_thread=False)
        self._conexion.executescript("""
            PRAGMA foreign_keys = ON;

            CREATE TABLE items (
                codigo TEXT PRIMARY KEY,
                capacidad INTEGER NOT NULL CHECK (capacidad >= 0),
                revision INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE asignaciones (
                codigo TEXT NOT NULL REFERENCES items(codigo),
                usuario_id TEXT NOT NULL,
                tipo TEXT NOT NULL CHECK (tipo IN ('prestado', 'reservado')),
                vence TEXT,
                PRIMARY KEY (codigo, usuario_id)
            );

            CREATE TABLE consultas (
                numero INTEGER PRIMARY KEY,
                codigo TEXT NOT NULL REFERENCES items(codigo),
                usuario_id TEXT NOT NULL
            );
        """)

    def registrar_item(self, codigo: str, capacidad: int) -> None:
        try:
            with self._lock, self._conexion:
                self._conexion.execute(
                    "INSERT INTO items (codigo, capacidad) VALUES (?, ?)",
                    (codigo, capacidad),
                )
        except sqlite3.IntegrityError as error:
            raise ErrorBiblioteca(
                f"No se puede registrar el código '{codigo}'."
            ) from error

    def leer_registros(self, codigo: str) -> tuple[Registro, ...]:
        with self._lock:
            return self._leer_registros(codigo)

    def _leer_registros(self, codigo: str) -> tuple[Registro, ...]:
        filas = self._conexion.execute(
            "SELECT usuario_id, tipo, vence FROM asignaciones WHERE codigo = ?",
            (codigo,),
        )
        return tuple(Registro(*fila) for fila in filas)

    def registrar_consulta(self, codigo: str, usuario_id: str) -> int:
        with self._lock, self._conexion:
            capacidad, _ = self._datos_item(codigo)
            if capacidad != 0:
                raise ErrorBiblioteca("Este ítem no es material de consulta en sala.")

            cursor = self._conexion.execute(
                "INSERT INTO consultas (codigo, usuario_id) VALUES (?, ?)",
                (codigo, usuario_id),
            )
            return cursor.lastrowid

    def aplicar(self, codigo: str, usuario_id: str, accion: Accion) -> Cambio:
        # El bloqueo cubre la lectura, la validación y la escritura.
        with self._lock, self._conexion:
            capacidad, revision_anterior = self._datos_item(codigo)
            if capacidad == 0:
                raise PrestamoNoPermitidoError(
                    "Este material solo se puede consultar en sala."
                )

            registros = self._leer_registros(codigo)
            anterior = next((r for r in registros if r.usuario_id == usuario_id), None)
            prestamos_anteriores = sum(r.tipo == "prestado" for r in registros)

            estado = estado_actual(registros, capacidad)
            tipo = getattr(estado, accion)(anterior)
            nuevo = self._nuevo_registro(usuario_id, tipo)
            self._guardar(codigo, usuario_id, anterior, nuevo)

            revision = next(self._revisiones)
            self._fijar_revision(codigo, revision)

            # Una devolución elimina una asignación y puede liberar una plaza.
            prestamos_finales = (
                prestamos_anteriores
                - int(anterior is not None and anterior.tipo == "prestado")
                + int(nuevo is not None and nuevo.tipo == "prestado")
            )
            return Cambio(
                codigo=codigo,
                usuario_id=usuario_id,
                anterior=anterior,
                revision_anterior=revision_anterior,
                revision=revision,
                quedo_disponible=(
                    prestamos_anteriores >= capacidad
                    and prestamos_finales < capacidad
                ),
            )

    def deshacer(self, cambio: Cambio) -> bool:
        with self._lock, self._conexion:
            capacidad, revision = self._datos_item(cambio.codigo)

            # Solo se revierte el último cambio que sigue vigente para el ítem.
            if revision != cambio.revision:
                raise ErrorBiblioteca("Hay una operación posterior sobre este ítem.")

            registros = self._leer_registros(cambio.codigo)
            actual = next((r for r in registros if r.usuario_id == cambio.usuario_id), None)
            prestamos_anteriores = sum(r.tipo == "prestado" for r in registros)
            self._guardar(cambio.codigo, cambio.usuario_id, actual, cambio.anterior)
            self._fijar_revision(cambio.codigo, cambio.revision_anterior)

            prestamos_finales = (
                prestamos_anteriores
                - int(actual is not None and actual.tipo == "prestado")
                + int(cambio.anterior is not None and cambio.anterior.tipo == "prestado")
            )
            return prestamos_anteriores >= capacidad and prestamos_finales < capacidad

    def _datos_item(self, codigo: str) -> tuple[int, int]:
        fila = self._conexion.execute(
            "SELECT capacidad, revision FROM items WHERE codigo = ?",
            (codigo,),
        ).fetchone()
        if fila is None:
            raise ErrorBiblioteca(f"El ítem '{codigo}' no está registrado.")
        return fila

    def _fijar_revision(self, codigo: str, revision: int) -> None:
        self._conexion.execute(
            "UPDATE items SET revision = ? WHERE codigo = ?",
            (revision, codigo),
        )

    def _nuevo_registro(self, usuario_id: str, tipo: TipoRegistro | None) -> Registro | None:
        if tipo is None:
            return None

        vence = None
        if tipo == "prestado":
            vence = (date.today() + timedelta(days=self._config.dias_prestamo)).isoformat()
        return Registro(usuario_id, tipo, vence)

    def _guardar(
        self,
        codigo: str,
        usuario_id: str,
        anterior: Registro | None,
        nuevo: Registro | None,
    ) -> None:
        if nuevo is None:
            self._conexion.execute(
                "DELETE FROM asignaciones WHERE codigo = ? AND usuario_id = ?",
                (codigo, usuario_id),
            )
            return

        if nuevo.tipo == "prestado" and (anterior is None or anterior.tipo != "prestado"):
            (total,) = self._conexion.execute(
                "SELECT COUNT(*) FROM asignaciones WHERE usuario_id = ? AND tipo = 'prestado'",
                (usuario_id,),
            ).fetchone()
            if total >= self._config.max_prestamos_usuario:
                raise ErrorBiblioteca("El usuario ha alcanzado su límite de préstamos activos.")

        self._conexion.execute(
            """INSERT INTO asignaciones (codigo, usuario_id, tipo, vence)
               VALUES (?, ?, ?, ?)
               ON CONFLICT (codigo, usuario_id) DO UPDATE
               SET tipo = excluded.tipo, vence = excluded.vence""",
            (codigo, usuario_id, nuevo.tipo, nuevo.vence),
        )