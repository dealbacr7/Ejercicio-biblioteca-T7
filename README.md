# Sistema de gestión de biblioteca

Implementación en Python, sin dependencias externas. La base SQLite en memoria
es compartida por todos los hilos del proceso.

## Ejecutar

Desde esta carpeta, ejecutar:

```powershell
python main.py
```

La demostración crea los distintos materiales, simula usuarios concurrentes,
muestra las notificaciones y ejecuta una reserva, una consulta en sala y el
deshacer de un comando.

Para ejecutar las pruebas:

```powershell
python -m unittest -v
```

## Patrones y módulos

- **Singleton:** `Configuracion` y `GestorBD` proporcionan configuración y un
  registro SQLite compartido y protegido por locks.
- **Factory Method:** `catalogo.py` crea libros físicos, revistas, material de
  consulta y libros online.
- **State:** `estados.py` valida las transiciones disponible, prestado y
  reservado. El libro online tiene cinco asignaciones simultáneas por defecto.
- **Command:** `prestar.py` implementa prestar, devolver, reservar y deshacer.
- **Observer:** `notificaciones.py` permite suscribir usuarios que reciben un
  aviso al liberarse una copia.
- **Concurrencia:** `concurrencia.py` coordina solicitudes simultáneas; la
  validación y actualización en `gestor_bd.py` se realizan atómicamente.

El material de consulta se registra como no prestable y solo admite
`consultar_en_sala`.
