# Spec 018 — Vuelco con flexión

> Estado: borrador (2026-12-09), pendiente de aprobación de la propietaria. Sale de la spec 006
> (decisión 1 de su reevaluación): la propietaria decidió el 2026-12-09 llevar aquí el vuelco con flexión
> hasta tener una fuente que cierre sus ecuaciones.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (regla 10 de
> `AGENTS.md`). Si una dependencia **dura** no está hecha, no se empieza: se
> avisa a la propietaria. Una **blanda** no bloquea. Antes del plan, la spec se
> reevalúa contra el estado actual (`/sdd-clarify`).

Fase 4 del roadmap de Block (`../../00_ROADMAP.md`; el mapa aún no la lista: se avisa al empezarla).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| S-006 Rotura por vuelco | este repositorio | **dura** | `006-rotura-por-vuelco` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-005 Resistencia de juntas | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| S-008 Cargas | este repositorio | blanda | `008-cargas` está en `spec/completed/` (trae el diálogo del punto de aplicación, al que esta añade las relaciones de corte y flexión) |
| Aydan, Shimizu e Ichikawa (1989) en `../Referencias/` | bibliografía | **dura** | el artículo está descargado: sus ecuaciones del vuelco y deslizamiento combinados son las 6.1 y 6.2 de Amini et al. (2012) |

La necesitan (dependencia dura): ninguna todavía.

Última reevaluación: ninguna todavía.

## Contexto y objetivo

El vuelco con flexión de Amini, Majdi y Veshadi (2012) alterna bloques que solo vuelcan o deslizan
(tipo 1) con columnas que además rompen por flexión (tracción por momento) o por corte a través de la
roca intacta (tipo 2), con la roca intacta como material (c, φ y resistencia a tracción); la base de las
columnas es perpendicular a la junta (sin escalones). El FS es, como en la spec 006, el factor de
reducción de la resistencia que lleva el bloque del pie al equilibrio límite.

Lo averiguado en la reevaluación de la 006 (2026-12-09), para empezar desde ahí:

- Con el manual de teoría del programa de referencia (tipo 1 como Goodman y Bray; tipo 2, el máximo de
  la fuerza de flexión, por momentos respecto al centro de la base con M = 2I/t · (σt/FS + R/t) y el
  menor de dos cálculos, y la de corte por la roca) no se reproducen sus casos de verificación de flexión
  1a–3c: 384 variantes de lo que el manual deja abierto, con un error medio de 0,15 en FS en la mejor.
- Con el artículo de Amini et al. (2012) y las alturas de su tabla 1 (Chalus) se reproducen a 3
  decimales las fuerzas de vuelco de bloque, de deslizamiento y de flexión de casi todas las columnas: la
  columna de arriba es de tipo 1 y se alternan hacia abajo; la fuerza del bloque que flecta actúa a
  λ = 1 de su altura; en el deslizamiento con cohesión de la base, P = Pₙ + [w(sin α − cos α tan φ₂) − c t]
  / (1 − tan φ₁ tan φ₂). No salen los modos combinados (ecuaciones 6.1 y 6.2, tomadas de Aydan et al. 1989)
  ni el corte por la roca, y por eso tampoco el FS publicado (2,6037).

## Usuarios / actores

- Geotécnico que estudia el vuelco de columnas que pueden romper por flexión.

## Historias de usuario

- H1: Como geotécnico quiero elegir entre el vuelco de bloques y el vuelco con flexión.
- H2: Como geotécnico quiero dar la resistencia de la roca intacta (c, φ, tracción).

## Requisitos funcionales (EARS)

Borrador, de la spec 006 original:

- **RF-1** (ubicuo): EL SISTEMA tendrá en «Ajustes del proyecto > Vuelco» el modelo «Block toppling» / «Vuelco de bloques» (por defecto) o «Block flexure toppling» / «Vuelco con flexión».
- **RF-2** (estado): MIENTRAS el modelo sea vuelco con flexión, EL SISTEMA pedirá en «Talud > Propiedades…» la resistencia de la roca intacta con Mohr-Coulomb (ángulo de fricción, cohesión y resistencia a tracción) [NECESITA ACLARACIÓN: valores por defecto; los ficheros de ejemplo de la referencia guardan c 0, φ 38°, σt 0].
- **RF-3** (estado): MIENTRAS el modelo sea vuelco con flexión, EL SISTEMA exigirá que la base general sea perpendicular a la junta de vuelco y, si no lo es, lo dirá [NECESITA ACLARACIÓN: ¿se ajusta sola o se pide al usuario?].
- **RF-4** (ubicuo): EL SISTEMA aplicará la fuerza del bloque superior que rompe por corte a 0,75 y la del que rompe por flexión a 0,9 de la altura de la junta (editables en el diálogo de la spec 008).
- **RF-5** (ubicuo): EL SISTEMA calculará el FS con Amini et al. (2012), con los modos combinados de Aydan et al. (1989).

## Requisitos no funcionales

| Caso | Fuente | Qué se compara |
|---|---|---|
| Chalus | Amini et al. (2012), tabla 1 | Fuerzas por columna a FS = 1 y FS 2,6037 |
| Galandrood | Amini et al. (2012), tabla 2 | Fuerzas por columna y FS 1,3802 |
| Flexión 1a–1d, 2a–2e, 3a–3c, Barton-Bandis, bulones, presión, sismo | Manual de verificación de vuelco con flexión del programa de referencia | FS 2,01 / 1,27 / 2,78 / 3,01; 1,61 / 0,96 / 2,27 / 1,16 / 1,76; 1,82 / 1,47 / 3,45 y los de cada tabla [NECESITA ACLARACIÓN: tolerancia frente a la referencia si su implementación difiere de Amini] |

## Fuera de alcance

- El vuelco de bloques (spec 006).

## Dudas abiertas

- [NECESITA ACLARACIÓN: ¿se valida contra Amini et al. (2012), la fuente científica, o contra la referencia, cuando no coincidan?]
