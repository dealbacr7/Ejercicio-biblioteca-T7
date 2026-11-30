from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from catalogo import ItemPrestamo
from contratos import LimiteAccesosError
from notificaciones import Usuario


def simular_acceso_simultaneo(
    item: ItemPrestamo, numero_usuarios: int
) -> tuple[Usuario, ...]:
    if numero_usuarios < 1:
        raise ValueError("Debe participar al menos un usuario.")

    usuarios = tuple(
        Usuario(f"{item.codigo}-U{i}", f"Usuario {i}")
        for i in range(1, numero_usuarios + 1)
    )
    barrera = Barrier(numero_usuarios)

    def intentar(usuario: Usuario) -> Usuario | None:
        barrera.wait()
        try:
            item.prestar(usuario)
        except LimiteAccesosError:
            return None
        return usuario

    with ThreadPoolExecutor(max_workers=numero_usuarios) as executor:
        return tuple(
            usuario
            for usuario in executor.map(intentar, usuarios)
            if usuario is not None
        )
