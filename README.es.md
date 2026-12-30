<picture><source media="(prefers-color-scheme: light)" srcset="./assets/hero-dia.svg"><img src="./assets/hero-noche.svg" width="100%" alt="Lilith CLI · Hoguera con runas"></picture>

[English](./README.md)

**Revisa los cambios de tu agente y sus pruebas en la misma terminal.**

Pide un cambio a Lilith CLI, compara las líneas y guarda tu decisión. Mira qué pasa cuando el reloj del faro marca las 18:00.

<picture><source media="(prefers-color-scheme: light)" srcset="./assets/badges-dia.svg"><img src="./assets/badges-noche.svg" width="100%" alt="Python 3.11+ · Textual · MIT"></picture>

<picture><img src="./assets/session.svg" width="100%" alt="Revisión de Beacon. Cambia > por >=, pasa la prueba y se acepta el cambio."></picture>

El faro debe encenderse a las 18:00. Al cambiar `>` por `>=`, el programa ya incluye esa primera hora. La sesión de Beacon reproduce un cambio de ejemplo sin conexión. El diff, el resultado de la prueba y la decisión proceden de la ejecución de TaskRun.

## Primeros pasos

Necesitas Python 3.11 o posterior y [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/BrierAinz/lilith-cli.git
cd lilith-cli
uv sync
uv run lilith --help
```

En Windows con Python 3.11, una ruta con caracteres como `ñ` puede provocar el error `No module named 'lilith_cli'` aunque la instalación termine bien. Ejecuta `uv sync --no-editable` y luego `uv run --no-editable lilith --help`. Conserva `--no-editable` después de `uv run` en las órdenes siguientes, incluida `start`.

[Configura un proveedor](docs/REFERENCE.md#la-hoguera--personal-workspace). Sustituye `PROJECT_DIR` por la ruta del proyecto y abre `uv run lilith start --root PROJECT_DIR`. Consulta las herramientas con `/capabilities` y pide un cambio pequeño con una prueba.

## La Hoguera

Elige un proyecto, busca una sesión y retoma el trabajo donde lo dejaste.

![La Hoguera con tres sesiones de Beacon en curso, en pausa y terminada](assets/hoguera.png)

## Antes de editar

En modo de revisión solo se ejecutan herramientas marcadas como de lectura. En modo de edición, Lilith puede cambiar archivos antes de que aceptes el diff. Al aceptarlo dejas constancia de tu revisión. Las credenciales, las acciones externas y los cambios irreversibles requieren autorización.

Si se corta la sesión, comprueba qué se guardó y qué llegó a ejecutarse antes de repetir una acción.

[Paquetes](README.md#whats-inside) · [Recuperación](docs/REFERENCE.md#verified-tasks-recovery-and-memory) · [Referencia en inglés](docs/REFERENCE.md) · [Seguridad](SECURITY.md) · [Licencia MIT](LICENSE)
