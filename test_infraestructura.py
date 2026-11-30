import unittest
from uuid import uuid4

from catalogo import CreadorLibroFisico, CreadorOnline
from concurrencia import simular_acceso_simultaneo
from contratos import ErrorBiblioteca
from gestor_bd import GestorBD
from notificaciones import Usuario
from prestar import (
    DevolverCommand,
    PrestarCommand,
    ReservarCommand,
    TerminalBiblioteca,
)


def codigo() -> str:
    return uuid4().hex


class InfraestructuraBibliotecaTests(unittest.TestCase):
    def test_singletons_comparten_instancia(self):
        from configuracion import Configuracion

        self.assertIs(Configuracion(), Configuracion())
        self.assertIs(GestorBD(), GestorBD())

    def test_concurrencia_respeta_copias_fisicas_y_online(self):
        fisico = CreadorLibroFisico().crear_item("Libro", codigo())
        online = CreadorOnline().crear_item("Ebook", codigo())

        self.assertEqual(len(simular_acceso_simultaneo(fisico, 10)), 1)
        self.assertEqual(len(simular_acceso_simultaneo(online, 10)), 5)
        self.assertTrue(online.esta_completo())

    def test_devolucion_notifica_y_reserva_se_convierte_en_prestamo(self):
        libro = CreadorLibroFisico().crear_item("Libro", codigo())
        titular = Usuario("titular", "Titular")
        en_espera = Usuario("espera", "En espera")
        libro.suscribir(en_espera)
        terminal = TerminalBiblioteca()

        terminal.ejecutar(PrestarCommand(libro, titular))
        terminal.ejecutar(ReservarCommand(libro, en_espera))
        terminal.ejecutar(DevolverCommand(libro, titular))

        self.assertEqual(len(en_espera.notificaciones), 1)
        self.assertEqual(type(libro.estado).__name__, "Reservado")

        prestar_reserva = PrestarCommand(libro, en_espera)
        terminal.ejecutar(prestar_reserva)
        self.assertEqual(type(libro.estado).__name__, "Prestado")

        terminal.deshacer()
        self.assertEqual(type(libro.estado).__name__, "Reservado")

    def test_material_de_consulta_no_se_puede_prestar(self):
        from catalogo import CreadorConsulta
        from contratos import PrestamoNoPermitidoError

        consulta = CreadorConsulta().crear_item("Atlas", codigo())
        with self.assertRaises(PrestamoNoPermitidoError):
            consulta.prestar(Usuario("lector", "Lector"))

        self.assertGreater(consulta.consultar_en_sala("lector"), 0)

    def test_comando_invalido_no_se_registra_en_historial(self):
        libro = CreadorLibroFisico().crear_item("Libro", codigo())
        terminal = TerminalBiblioteca()
        with self.assertRaises(ErrorBiblioteca):
            terminal.ejecutar(DevolverCommand(libro, Usuario("x", "X")))

        # Aún no hay ningún comando válido que deshacer.
        terminal.deshacer()
        self.assertEqual(type(libro.estado).__name__, "Disponible")


if __name__ == "__main__":
    unittest.main()