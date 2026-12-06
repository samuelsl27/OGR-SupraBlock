# Spec NNN — <Nombre de la funcionalidad>

> Estado: borrador | en clarificación | aprobada (AAAA-MM-DD) | hecha

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (regla 10 de
> `AGENTS.md`). Si una dependencia **dura** no está hecha, no se empieza: se
> avisa a la propietaria. Una **blanda** no bloquea. Antes del plan, la spec se
> reevalúa contra el estado actual (`/sdd-clarify`).

Fase N del roadmap de Block (`../../00_ROADMAP.md`).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| X-NNN <título> | este repositorio / OGR-CoreBlock / … | **dura** o blanda | <cómo se comprueba> |

La necesitan (dependencia dura): …

Última reevaluación: ninguna todavía (fecha y estado de sus dependencias ese día).

## Contexto y objetivo

Qué problema resuelve y por qué merece la pena (un párrafo). Referencias:
análisis en `../../../../Referencias/`, bibliografía con autor y año.

## Usuarios / actores

- Geotécnico que …

## Historias de usuario

- H1: Como <rol> quiero <acción> para <beneficio>.

## Requisitos funcionales (EARS)

Un requisito, una frase, verificable. Un patrón por requisito:

- **RF-1** (ubicuo): EL SISTEMA <hará …>.
- **RF-2** (evento): CUANDO <disparador>, EL SISTEMA <hará …>.
- **RF-3** (estado): MIENTRAS <estado>, EL SISTEMA <hará …>.
- **RF-4** (opcional): DONDE <característica>, EL SISTEMA <hará …>.
- **RF-5** (no deseado): SI <condición>, ENTONCES EL SISTEMA <hará …>.

## Requisitos no funcionales

Solo los que apliquen: validación numérica (contra qué referencia y con
qué tolerancia), rendimiento (< 400 ms al editar), idiomas (EN/ES),
API/MCP, formato de fichero.

## UX

Si la feature toca la interfaz: qué reglas de la
[guía de interfaz](../../constitution/guia-de-interfaz.md) aplica y cómo. Copiar
aquí su lista de comprobación y marcarla al validar.

## Casos límite

- …

## Fuera de alcance

- …

## Criterios de finalización

- Todos los RF con su test en verde y la suite entera en verde.
- Demostración manual del flujo principal en los dos idiomas y los dos temas (si toca la interfaz).

## Dudas abiertas

- [NECESITA ACLARACIÓN: pregunta concreta]
