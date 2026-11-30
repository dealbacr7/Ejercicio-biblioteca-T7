from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from prestar import DevolverCommand, PrestarCommand, ReservarCommand, TerminalBiblioteca
from contratos import LimiteAccesosError, PrestamoNoPermitidoError
from catalogo import (
    CreadorConsulta,
    CreadorLibroFisico,
    CreadorOnline,
    CreadorRevista,
    ItemPrestamo,
)
from configuracion import Configuracion
from gestor_bd import GestorBD
from notificaciones import Usuario


def titulo(numero: int, texto: str, patron: str) -> None:
    print()
    print("=" * 70)
    print(f" {numero}. {texto}")
    print(f"    Patrón: {patron}")
    print("=" * 70)


def simular_prestamos(item: ItemPrestamo, usuarios: tuple[Usuario, ...]) -> tuple[Usuario, ...]:
    """Hace competir a los usuarios por las plazas del mismo ítem."""
    if not usuarios:
        return ()

    # La barrera espera a que estén listos todos los hilos.
    salida = Barrier(len(usuarios), timeout=10)

    def intentar(usuario: Usuario) -> Usuario | None:
        terminal = TerminalBiblioteca()
        salida.wait()

        try:
            terminal.ejecutar(PrestarCommand(item, usuario))
        except LimiteAccesosError:
            return None
        return usuario

    with ThreadPoolExecutor(max_workers=len(usuarios)) as grupo:
        return tuple(
            usuario for usuario in grupo.map(intentar, usuarios)
            if usuario is not None
        )


def nombres(usuarios) -> str:
    return ", ".join(usuario.nombre for usuario in usuarios) or "nadie"


def main() -> None:
    # ------------------------------------------------------------------
    titulo(1, "CONFIGURACIÓN Y BASE DE DATOS ÚNICAS", "Singleton")
    config = Configuracion()
    print(f"Configuración: {config.copias_online} copias online, "
          f"{config.dias_prestamo} días de préstamo, "
          f"máximo {config.max_prestamos_usuario} préstamos por usuario.")
    print(f"¿Configuracion() devuelve siempre el mismo objeto? {Configuracion() is config}")
    print(f"¿GestorBD() devuelve siempre el mismo objeto?      {GestorBD() is GestorBD()}")

    # ------------------------------------------------------------------
    titulo(2, "CREACIÓN DEL CATÁLOGO", "Factory Method")
    print("Cada creador fabrica un tipo distinto de material:")
    libro = CreadorLibroFisico().crear_item("El Quijote", "L001")
    revista = CreadorRevista().crear_item("National Geographic", "R001")
    consulta = CreadorConsulta().crear_item("Enciclopedia", "C001")
    online = CreadorOnline().crear_item("Python desde cero", "O001")
    for item in (libro, revista, consulta, online):
        print(f"  - {item.mostrar_informacion()}")

    usuarios = tuple(Usuario(f"U{i}", f"Lector {i}") for i in range(1, 9))
    print(f"\nLectores registrados: {nombres(usuarios)}")

    # ------------------------------------------------------------------
    titulo(3, "8 LECTORES PIDEN EL MISMO LIBRO FÍSICO A LA VEZ", "Hilos + Command")
    print(f"Los 8 lectores intentan llevarse '{libro.titulo}' en el mismo instante,")
    print("cada uno desde su propio hilo. Solo hay 1 copia.")
    ganadores_libro = simular_prestamos(libro, usuarios)
    print(f"\n  Resultado: {len(ganadores_libro)} de {len(usuarios)} lo consiguen "
          f"-> se lo lleva {nombres(ganadores_libro)}.")
    print(f"  Estado de '{libro.titulo}': {type(libro.estado).__name__}")

    # ------------------------------------------------------------------
    titulo(4, "8 LECTORES ABREN EL MISMO LIBRO ONLINE A LA VEZ", "Hilos + Command")
    print(f"'{online.titulo}' admite como máximo {online.capacidad_prestamo} lectores simultáneos.")
    ganadores_online = simular_prestamos(online, usuarios)
    rechazados = [u for u in usuarios if u not in ganadores_online]
    print(f"\n  Resultado: {len(ganadores_online)} de {len(usuarios)} acceden.")
    print(f"  Leyendo:    {nombres(ganadores_online)}")
    print(f"  Rechazados: {nombres(rechazados)}")
    print(f"  ¿Está completo? {online.esta_completo()}")

    if len(ganadores_libro) != 1 or len(ganadores_online) != 5:
        raise RuntimeError("La simulación no respetó la capacidad de los ítems.")

    # ------------------------------------------------------------------
    titulo(5, "AVISO CUANDO EL LIBRO VUELVE A ESTAR DISPONIBLE", "Observer")
    titular = ganadores_libro[0]
    en_espera = tuple(u for u in usuarios if u != titular)
    for usuario in en_espera:
        libro.suscribir(usuario)
    print(f"Los {len(en_espera)} lectores que se quedaron sin libro se suscriben para recibir un aviso.")
    print(f"\n{titular.nombre} devuelve '{libro.titulo}'. Avisos enviados:")
    TerminalBiblioteca().ejecutar(DevolverCommand(libro, titular))
    print(f"\n  Estado de '{libro.titulo}': {type(libro.estado).__name__}")

    # ------------------------------------------------------------------
    titulo(6, "RESERVAR Y DESHACER", "State + Command")
    lector = en_espera[0]
    terminal = TerminalBiblioteca()
    print(f"Estado inicial de '{libro.titulo}': {type(libro.estado).__name__}")

    terminal.ejecutar(ReservarCommand(libro, lector))
    print(f"{lector.nombre + ' reserva el libro':<36} -> estado: {type(libro.estado).__name__}")

    otro = en_espera[1]
    try:
        TerminalBiblioteca().ejecutar(PrestarCommand(libro, otro))
    except Exception as error:
        print(f"{otro.nombre + ' intenta llevárselo':<36} -> RECHAZADO: {error}")

    terminal.deshacer()
    print(f"{'Se deshace la reserva de ' + lector.nombre:<36} -> estado: {type(libro.estado).__name__}")

    # ------------------------------------------------------------------
    titulo(7, "MATERIAL DE CONSULTA", "Factory Method (producto con reglas propias)")
    print(f"{lector.nombre} intenta llevarse '{consulta.titulo}' a casa:")
    try:
        TerminalBiblioteca().ejecutar(PrestarCommand(consulta, lector))
    except PrestamoNoPermitidoError as error:
        print(f"  -> RECHAZADO: {error}")

    numero = consulta.consultar_en_sala(lector)
    print(f"En su lugar, pide consultarla en sala -> petición registrada con el número {numero}.")

    print()
    print("=" * 70)
    print(" Demostración terminada: todas las funcionalidades se han ejecutado.")
    print("=" * 70)


if __name__ == "__main__":
    main()