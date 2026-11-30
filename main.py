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
from notificaciones import Usuario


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


def main() -> None:
    libro = CreadorLibroFisico().crear_item("El Quijote", "L001")
    revista = CreadorRevista().crear_item("National Geographic", "R001")
    consulta = CreadorConsulta().crear_item("Enciclopedia", "C001")
    online = CreadorOnline().crear_item("Python desde cero", "O001")

    print("CATÁLOGO")
    for item in (libro, revista, consulta, online):
        print(item.mostrar_informacion())

    usuarios = tuple(Usuario(f"U{i}", f"Lector {i}") for i in range(1, 9))
    for usuario in usuarios:
        libro.suscribir(usuario)

    print("\nPRÉSTAMOS CONCURRENTES")
    ganadores_libro = simular_prestamos(libro, usuarios)
    ganadores_online = simular_prestamos(online, usuarios)
    print(f"{libro.titulo}: {len(ganadores_libro)} de {len(usuarios)} préstamos concedidos.")
    print(f"{online.titulo}: {len(ganadores_online)} de {len(usuarios)} accesos concedidos.")

    if len(ganadores_libro) != 1 or len(ganadores_online) != 5:
        raise RuntimeError("La simulación no respetó la capacidad de los ítems.")

    titular = ganadores_libro[0]
    lector_en_espera = next(usuario for usuario in usuarios if usuario != titular)

    terminal_titular = TerminalBiblioteca()
    terminal_titular.ejecutar(DevolverCommand(libro, titular))
    aviso = lector_en_espera.notificaciones[-1]
    print(f"{lector_en_espera.nombre} recibe el aviso: {aviso}")

    terminal_reserva = TerminalBiblioteca()
    terminal_reserva.ejecutar(ReservarCommand(libro, lector_en_espera))
    print(f"Estado tras reservar: {type(libro.estado).__name__}")

    terminal_reserva.deshacer()
    print(f"Estado tras deshacer: {type(libro.estado).__name__}")

    print("\nCONSULTA EN SALA")
    try:
        terminal_reserva.ejecutar(PrestarCommand(consulta, lector_en_espera))
    except PrestamoNoPermitidoError as error:
        print(error)

    numero = consulta.consultar_en_sala(lector_en_espera)
    print(f"Petición de consulta en sala registrada con el número {numero}.")


if __name__ == "__main__":
    main()