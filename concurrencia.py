import threading
from concurrent.futures import ThreadPoolExecutor

from notificaciones import Usuario
from catalogo import LibroFisico, LibroOnline


def simular_acceso_simultaneo(item, numero_usuarios):

    usuarios = [
        Usuario(i, f"Usuario {i}")
        for i in range(1, numero_usuarios + 1)
    ]

    barrera = threading.Barrier(numero_usuarios)

    def intentar_prestamo(usuario):
        barrera.wait()
        return item.prestar(usuario)

    with ThreadPoolExecutor(
        max_workers=numero_usuarios
    ) as executor:

        resultados = list(
            executor.map(intentar_prestamo, usuarios)
        )

    exitos = sum(r is True for r in resultados)
    rechazados = numero_usuarios - exitos

    print(f"\nMaterial: {item.titulo}")
    print(f"Usuarios: {numero_usuarios}")
    print(f"Préstamos realizados: {exitos}")
    print(f"Préstamos rechazados: {rechazados}")

    # Liberamos los préstamos para no afectar a otras pruebas
    for usuario, resultado in zip(usuarios, resultados):
        if resultado is True:
            item.devolver(usuario)

    return exitos


def prueba_libro_fisico():

    libro = LibroFisico(1, "Don Quijote")

    exitos = simular_acceso_simultaneo(libro, 10)

    assert exitos == 1, "Error de concurrencia en libro físico"

    print("Prueba de libro físico superada.")


def prueba_libro_online():

    libro = LibroOnline(2, "Programación en Python")

    exitos = simular_acceso_simultaneo(libro, 10)

    assert exitos == 5, "Error de concurrencia en libro online"

    print("Prueba de libro online superada.")


def prueba_observer():

    libro = LibroFisico(3, "El principito")

    usuario1 = Usuario(101, "Ana")
    usuario2 = Usuario(102, "Pedro")
    usuario3 = Usuario(103, "María")

    assert libro.prestar(usuario1) is True

    libro.suscribir(usuario2)
    libro.suscribir(usuario3)

    libro.devolver(usuario1)

    assert len(usuario2.notificaciones) == 1
    assert len(usuario3.notificaciones) == 1

    print("Prueba Observer superada.")


def prueba_condiciones_carrera():

    for i in range(50):

        print(f"\nIteración {i + 1}")

        prueba_libro_fisico()
        prueba_libro_online()

    print("\nPrueba de condiciones de carrera superada.")


if __name__ == "__main__":

    print("\n--- PRUEBA LIBRO FÍSICO ---")
    prueba_libro_fisico()

    print("\n--- PRUEBA LIBRO ONLINE ---")
    prueba_libro_online()

    print("\n--- PRUEBA OBSERVER ---")
    prueba_observer()

    print("\n--- PRUEBA CONDICIONES DE CARRERA ---")
    prueba_condiciones_carrera()

    print("\nTodas las pruebas han sido superadas.")