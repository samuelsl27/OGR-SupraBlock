---
name: sdd-clarify
description: Revisa como QA una spec de OGR-SupraBlock antes del plan (fase 2 del flujo SDD). Úsala cuando se pida revisar, clarificar o auditar un spec.md. Solo detecta problemas; no propone soluciones ni reescribe.
argument-hint: "<NNN de la spec>"
---

# Clarificación

**Paso 0 — dependencias y reevaluación (regla 10 de `AGENTS.md`).** Lee la
sección «Dependencias» de la spec y comprueba cada dependencia **dura** como
dice la regla 10. Si falta alguna, **para** y avisa a la propietaria con la
lista de lo que falta; no sigas sin su decisión expresa. Si están todas,
**reevalúa** la spec contra el estado de hoy: lee el código y las specs de las
que depende (las terminadas, como quedaron) y añade un quinto bloque,
**«Desfasado»**, con lo que la spec da por supuesto y ya no es así (nombres,
unidades, interfaces, decisiones posteriores, dependencias que faltan en la
tabla). Al cerrar la clarificación, apunta la fecha en «Última reevaluación».

Lee `AGENTS.md`, `spec/constitution/` y `spec/features/<NNN>-*/spec.md` (las terminadas, en `spec/completed/`).
No reescribas la spec. Devuelve cuatro bloques numerados (y el quinto, «Desfasado», del paso 0):

1. **Ambigüedades**: requisitos con más de una lectura, adjetivos sin
   medida, términos sin definir (¿qué unidad?, ¿qué tensión?).
2. **Contradicciones**: entre RF, con otras specs o con el código actual.
3. **Casos límite sin cubrir**: valores cero/negativos/extremos, material
   sin datos, idioma español, tema oscuro, ficheros antiguos, API/MCP.
4. **Choques con la constitución**: principios, guía de interfaz (B1–B12 de OGR-CoreBlock),
   reglas de `AGENTS.md`, referencia numérica ausente.

Cada punto cita el RF o la sección. **No propongas soluciones** hasta que
te las pidan. Después, con las respuestas de la propietaria, actualiza
`spec.md` (quitando los `[NECESITA ACLARACIÓN]` resueltos), enseña el diff
y espera la aprobación.
