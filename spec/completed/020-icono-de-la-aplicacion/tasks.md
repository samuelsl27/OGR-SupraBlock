# Tareas 020 — Icono de la aplicación

> En orden. Cada una deja la suite en verde.

- [x] **T1** Copiar el juego de iconos a `gui/icons/app/` y declararlo en `package-data` — RF-1
  - Hecho cuando: `test_rf1_*` de `test_app_icon.py` en verde.
- [x] **T2** `gui/app_icon.py`; el icono en `MainWindow` y en la aplicación — RF-2, RF-3
  - Hecho cuando: `test_rf2_*` y `test_rf3_*` en verde.
- [x] **T3** La identidad de la barra de tareas en `__main__` — RF-4
  - Hecho cuando: `test_rf4_*` en verde y el programa, abierto en Windows, con su icono en la barra de tareas.

## Validación (2026-12-20)

Suite entera (`tests/_runner.py`, sin `--dev-core`, núcleo `v0.1.19` instalado, en paralelo): **Passed: 1549
Failed: 0 Skipped: 1** (el omitido es el del runner con `--dev-core`); los 26 tests de tiempos, al final y solos,
pasaron.

| RF | Test | Resultado |
|---|---|---|
| RF-1 | `test_app_icon.py::test_rf1_the_icon_files_are_the_suite_set`, `::test_rf1_an_installed_copy_carries_them`; el ejecutable los lleva (`--self-test`, comprobación `icons`, spec 021) | Cumple |
| RF-2 | `test_app_icon.py::test_rf2_small_sizes_use_their_own_masters` | Cumple |
| RF-3 | `test_app_icon.py::test_rf3_every_window_and_its_dialogs_have_the_icon` (dos ventanas, un diálogo y una ventana sin padre) | Cumple |
| RF-4 | `test_app_icon.py::test_rf4_the_taskbar_identity_is_set_before_the_first_window` | Cumple |

Demostración: el ejecutable congelado (spec 021) abierto en este PC muestra el icono en la barra de título («Project 1
— OGR SupraBlock») y en su botón propio de la barra de tareas (capturas del 2026-12-20).
