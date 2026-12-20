# Plan 020 — Icono de la aplicación

> Estado: hecho (2026-12-20). Sigue la spec 036 de OGR Data, que resolvió lo mismo.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Los archivos tal cual** en `ogr_suprablock/gui/icons/app/`: los PNG de 16 a 512 px, el `.ico` y el SVG maestro de `Web/desarrollo/iconos/` (`png/ogr-suprablock/`, `ico/`, `svg/ogr-suprablock.svg`), y `package-data` en `pyproject.toml` para que viajen con una instalación no editable y con el ejecutable (spec 021). | Generarlos aquí desde el SVG: duplica el generador de la suite y se desfasaría de él. El PNG de 1024 px no se lleva: Qt no lo usa en ninguna pantalla y el `.icns` (macOS) queda fuera de la 021. | RF-1 |
| **`gui/app_icon.py`**: `app_icon()` añade cada PNG con su tamaño a un `QIcon`; Qt elige el más cercano, así que a 16, 24 y 32 px pinta el máster ajustado a píxel. | Un solo PNG grande: Qt lo reduce y a 16 px queda borroso. | RF-2 |
| **Dos sitios**: la ventana de proyecto (`MainWindow.__init__`) y la aplicación (`SupraBlockApp.__init__`, `qapp.setWindowIcon`). Los diálogos y la ventana del informe toman el de su padre; una ventana sin padre, el de la aplicación. | Solo en `__main__`, como OGR Data: una ventana creada desde un script o un test no lo tendría. | RF-3 |
| **`set_windows_app_id()`** con `OpenGeoRock.OGRSupraBlock` en `__main__`, antes de crear la `QApplication`; devuelve si lo pudo fijar y nunca impide arrancar. | Fijarlo tras la primera ventana: Windows ya la habría agrupado con `python.exe`. | RF-4 |

## Capas y archivos

| Capa | Archivo | Cambio |
|---|---|---|
| gui | `gui/icons/app/*` (nuevos) | los 13 archivos del icono |
| gui | `gui/app_icon.py` (nuevo) | `app_icon`, `icon_file`, `set_windows_app_id` |
| gui | `gui/main_window.py`, `gui/app.py` | el icono de la ventana y de la aplicación |
| — | `__main__.py` | la identidad de la barra de tareas |
| — | `pyproject.toml` | `package-data` del icono |

## Tests

`tests/test_app_icon.py`: los archivos y sus tamaños (RF-1), el `package-data` (RF-1), los másteres pequeños frente al
dibujo reducido (RF-2), el icono en dos ventanas, un diálogo y una ventana sin padre (RF-3) y la identidad antes de la
`QApplication` (RF-4).
