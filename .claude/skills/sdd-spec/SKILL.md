---
name: sdd-spec
description: Crea, cambia o revisa una spec de OGR-SupraBlock (fase 1 y 7 del flujo SDD). Úsala cuando se pida una funcionalidad nueva, un cambio de requisitos o escribir/actualizar un spec.md. Entrevista, escribe spec/features/NNN-nombre/spec.md con RF en EARS y pide aprobación. No escribe código.
argument-hint: "<idea o número de spec a cambiar>"
---

# Spec (qué y por qué)

**Paso 0 — dependencias (regla 10 de `AGENTS.md`).** En una spec nueva,
rellena su sección «Dependencias» (cada spec que necesita, dura o blanda, y
cuándo cuenta como hecha) y añade la spec a «La necesitan» de las suyas. En un
cambio (fase 7), comprueba si cambian sus dependencias o las specs que la
necesitan, y dilo en el diff.

La spec es el contrato: si algo no está en ella, no se implementa.

## Proceso

1. **Lee el contexto**: `AGENTS.md`, `spec/constitution/` (principios,
   misión, roadmap, guía de interfaz) y las specs relacionadas en `spec/features/` (en curso) y
   `spec/completed/` (terminadas).
2. **Entrevista**: preguntas **de una en una**, como mucho 6, esperando
   cada respuesta. Céntrate en casos límite, comportamiento ante errores,
   referencia numérica y fuera de alcance. Sin soluciones técnicas: si
   preguntan «¿cómo lo harías?», vuelve al qué. Sáltate lo que tenga un
   valor por defecto obvio.
3. **Número**: el siguiente libre de tres cifras mirando `spec/features/`
   y `spec/completed/` (una sola numeración); la spec nueva va a `spec/features/`;
   copia `spec/features/000-plantilla/` a `NNN-nombre-en-kebab-case/`.
4. **Escribe** `spec.md` con la plantilla, sin saltarte secciones.
   Requisitos numerados RF-1, RF-2… en EARS, verificables. Si toca la
   interfaz, rellena la sección UX con las reglas de
   `spec/constitution/guia-de-interfaz.md` que aplican.
5. **Lo desconocido** se marca `[NECESITA ACLARACIÓN: pregunta concreta]`.
   Nunca rellenes un hueco inventando, y menos una fórmula.
6. **Pide aprobación explícita.** No pases al plan ni escribas código sin ella.
   Añade la spec al backlog de `spec/constitution/roadmap.md`.

## Cambio de una spec existente (fase 7)

No toques código. Edita el `spec.md`, enseña el diff y espera el OK.

## Reglas

- Solo qué y por qué: nada de stack, archivos, esquemas, algoritmos ni firmas.
- Siempre «Fuera de alcance».
- Un requisito, una frase. Sin adjetivos que no se miden («rápido»,
  «intuitivo»): «redibuja en < 400 ms», «se ve sin desplazar a 1366×768».
- En español; los nombres de la interfaz entre comillas en inglés y
  español cuando ambos importen.

## EARS (un patrón por requisito)

| Patrón | Forma |
|---|---|
| Ubicuo | EL SISTEMA <hará> |
| Evento | CUANDO <disparador>, EL SISTEMA <hará> |
| Estado | MIENTRAS <estado>, EL SISTEMA <hará> |
| Opcional | DONDE <característica>, EL SISTEMA <hará> |
| No deseado | SI <condición>, ENTONCES EL SISTEMA <hará> |

Bien: «CUANDO el usuario cambie GSI, EL SISTEMA redibujará las dos
envolventes en menos de 400 ms.» Mal: «La gráfica se actualiza rápido y
bien.»
