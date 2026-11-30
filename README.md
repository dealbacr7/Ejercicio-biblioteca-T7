<div align="center">

# 📚 Sistema de gestión de biblioteca

**Tema 7 · Patrones de software**

Arquitectura en Python para gestionar los préstamos de una biblioteca, con varios usuarios accediendo a la vez mediante hilos.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Dependencias](https://img.shields.io/badge/dependencias-ninguna-brightgreen)
![Tests](https://img.shields.io/badge/tests-unittest-blue)

</div>

---

## 📑 Índice

- [Cómo ejecutarlo](#-cómo-ejecutarlo)
- [Patrones utilizados](#-patrones-utilizados)
- [Estructura del proyecto](#-estructura-del-proyecto)
- [Diagramas](#-diagramas)
- [Equipo y trabajo realizado](#-equipo-y-trabajo-realizado)

---

## 🚀 Cómo ejecutarlo

No hace falta instalar nada: solo Python. Desde la carpeta del proyecto:

```powershell
# Demostración completa
python main.py

# Pruebas automáticas
python -m unittest -v
```

La demostración crea los distintos materiales, simula usuarios concurrentes, muestra las notificaciones y ejecuta una reserva, una consulta en sala y el deshacer de un comando.

---

## 🧩 Patrones utilizados

| Patrón | Dónde | Qué hace |
|---|---|---|
| 🔒 **Singleton** | `configuracion.py`, `gestor_bd.py` | Una única configuración global y un único registro de préstamos (SQLite en memoria), compartidos por todos los hilos y protegidos con locks. |
| 🏭 **Factory Method** | `catalogo.py` | Crea libros físicos, revistas, material de consulta y libros online. |
| 🔄 **State** | `estados.py` | Controla las transiciones entre **Disponible**, **Prestado** y **Reservado**. |
| 🎮 **Command** | `prestar.py` | Encapsula las acciones **prestar**, **devolver** y **reservar**, con historial para **deshacer**. |
| 🔔 **Observer** | `notificaciones.py` | Avisa a los usuarios suscritos cuando un ítem vuelve a estar disponible. |
| 🧵 **Concurrencia** | `concurrencia.py`, `gestor_bd.py` | Varios usuarios piden el mismo ítem a la vez; la validación y el registro son atómicos. |

### 📖 Tipos de material

| Material | Préstamo | Detalle |
|---|:---:|---|
| Libro físico | ✅ | Una copia: solo un usuario a la vez. |
| Revista | ✅ | Una copia: solo un usuario a la vez. |
| Material de consulta | ❌ | No sale de la biblioteca, solo admite `consultar_en_sala`. |
| Libro online | ✅ | Hasta **5 usuarios simultáneos**. |

---

## 🗂️ Estructura del proyecto

```
Ejercicio-biblioteca-T7/
├── main.py                   # Demostración del sistema completo
├── configuracion.py          # Singleton: configuración global
├── gestor_bd.py              # Singleton: registro de préstamos (SQLite)
├── contratos.py              # Excepciones, tipos e interfaces comunes
├── catalogo.py               # Factory Method: ítems y creadores
├── estados.py                # State: Disponible / Prestado / Reservado
├── prestar.py                # Command: comandos y TerminalBiblioteca
├── notificaciones.py         # Observer: Usuario
├── concurrencia.py           # Simulación multihilo
└── test_infraestructura.py   # Pruebas automáticas
```

---

## 🖼️ Diagramas

- **Esquema de arquitectura:** [`Esquema_de_arquitectura.png`](Esquema_de_arquitectura.png)
- **Diagrama UML:** [`Diagrama UML del sistema bibliotecario.png`](Diagrama%20UML%20del%20sistema%20bibliotecario.png)

---

## 👥 Equipo y trabajo realizado

| Integrante | GitHub | Parte |
|---|---|---|
| David Luna | [@dlunam](https://github.com/dlunam) | 🔒 Singleton e infraestructura |
| Sergio | [@Sergio100007](https://github.com/Sergio100007) | 🏭 Factory Method |
| Rafa | [@dealbacr7](https://github.com/dealbacr7) | 🔄 State, 🎮 Command y organización |
| Carlos | [@Caarloos007](https://github.com/Caarloos007) | 🔔 Observer, 🧵 concurrencia, UML e integración |
| Claudia | [@clau-arganza](https://github.com/clau-arganza) | 🖼️ Esquema de arquitectura |
| Javi | [@javiersantos22](https://github.com/javiersantos22) | 📁 Estructura inicial |

<details>
<summary><b>David Luna</b>: Singleton e infraestructura</summary>

- `configuracion.py`: Singleton de configuración global (copias online, días de préstamo y máximo de préstamos por usuario), con doble comprobación y lock.
- `gestor_bd.py`: Singleton `GestorBD` con la base SQLite compartida y protegida por locks, donde se registran préstamos, devoluciones, reservas y consultas en sala.
- `contratos.py`: contratos comunes (excepciones, `Registro`, `Cambio` y la interfaz `Observador`).
- `main.py`: programa principal con la demostración.

</details>

<details>
<summary><b>Sergio</b>: Factory Method</summary>

- `catalogo.py` (subido como `parte2.py`): clase abstracta `ItemPrestamo` y sus productos `LibroFisico`, `Revista`, `MaterialConsulta` y `LibroOnline`.
- Creadores `CreadorItem`, `CreadorLibroFisico`, `CreadorRevista`, `CreadorConsulta` y `CreadorOnline`.
- Material de consulta que no sale de la biblioteca y libro online con un máximo de 5 accesos simultáneos.

</details>

<details>
<summary><b>Rafa</b>: State, Command y organización</summary>

- Creación del repositorio y reparto inicial de tareas.
- `prestar.py`: estados `Disponible`, `Prestado` y `Reservado`, comandos `PrestarCommand`, `DevolverCommand` y `ReservarCommand`, e invocador `TerminalBiblioteca` con historial para deshacer.

</details>

<details>
<summary><b>Carlos</b>: Observer, concurrencia, UML e integración</summary>

- `notificaciones.py`: `Usuario` como observador que recibe avisos cuando un ítem queda disponible.
- `concurrencia.py`: simulación de varios usuarios pidiendo el mismo ítem a la vez.
- `test_infraestructura.py`: pruebas automáticas (concurrencia, Observer, reservas, deshacer y Singleton).
- `Diagrama UML del sistema bibliotecario.png`.
- Integración de todas las partes: separó los estados en `estados.py` y adaptó `catalogo.py`, `prestar.py`, `gestor_bd.py` y `main.py` para que funcionen juntos.

</details>

<details>
<summary><b>Claudia</b>: esquema de arquitectura</summary>

- `Esquema_de_arquitectura.png`.

</details>

<details>
<summary><b>Javi</b>: estructura inicial</summary>

- Creación de los archivos base del proyecto: `configuracion.py`, `contratos.py`, `gestor_bd.py`, `main.py` y `test_infraestructura.py`.

</details>
