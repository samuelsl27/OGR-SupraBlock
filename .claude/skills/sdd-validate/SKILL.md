---
name: sdd-validate
description: Valida una spec de OGR-SupraBlock terminada contra sus requisitos (fase 6 del flujo SDD). Úsala cuando todas las tareas estén hechas y se pida validar, cerrar o dar por terminada una spec.
argument-hint: "<NNN de la spec>"
---

# Validación

**Paso 0 — dependencias (regla 10 de `AGENTS.md`).** Una spec no se da por
completa si alguna de sus dependencias **duras** no lo está: compruébalas como
dice la regla 10 (en un programa, contra la etiqueta de OGR-CoreBlock que fija
`pyproject.toml`, no contra `--dev-core`). Si falta alguna, el veredicto es
**incompleta** y se dice por qué.

1. Ejecuta la suite entera y apunta el resultado.
2. Recorre la spec RF a RF y devuelve una tabla:

   | RF | Test que lo cubre | Resultado |
   |---|---|---|

   Un RF sin test es un hueco: dilo, no lo des por bueno.
3. Si la spec toca la interfaz: marca su lista UX mirando la ventana de
   verdad (capturas offscreen con `QT_QPA_FONTDIR=C:/Windows/Fonts`, en
   inglés y español y en los dos temas) y di qué regla falla.
4. Comprueba los criterios de finalización de la spec y los «Hecho
   cuando» de `tasks.md`.
5. Veredicto: **completa** / **incompleta** (con la lista de lo que falta).
   Si es completa, propón actualizar el estado de la spec y
   `spec/constitution/roadmap.md`, y espera el OK.
6. Con el OK, si no queda nada pendiente (ninguna tarea sin marcar, ninguna
   fuente por encontrar), mueve la carpeta con
   `git mv spec/features/NNN-x spec/completed/` y corrige los enlaces
   relativos que apunten a ella (el roadmap, otras specs). Si queda algo
   pendiente, se queda en `spec/features/` y el pendiente se dice en su
   `tasks.md`.
