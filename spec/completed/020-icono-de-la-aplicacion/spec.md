# Spec 020 — Icono de la aplicación

> Estado: hecha (2026-12-20), validada (ver tasks.md). Aprobada el 2026-12-20. Pedida por la propietaria el 2026-12-20
> («de la carpeta de WEB donde están los iconos coge el icono de SupraBlock, y
> que el programa ya tenga icono»), junto con el instalador de la spec 021, en
> una sola orden: spec, plan, tareas e implementación.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (regla 10 de
> `AGENTS.md`).

Fuera de las fases del roadmap de Block: es empaquetado, no cálculo.

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| 001 Ventana, proyecto y esqueleto | este repositorio | **dura** | en `spec/completed/` y «Hecho» en el roadmap: sí |
| Icono de OGR SupraBlock aprobado | carpeta de iconos de la suite (`Web/desarrollo/iconos/`, no versionada aquí) | **dura** | su juego de PNG, ICO y SVG exportado: sí (ronda 1 de los iconos de Block, propuesta 1, 2026-12-20) |

La necesita (dependencia dura): 021.

Última reevaluación: 2026-12-20, las dos dependencias hechas.

## Contexto y objetivo

OGR SupraBlock se abre con el icono genérico de Qt en la barra de título y con
el de Python en la barra de tareas de Windows (el proceso es `python.exe`). La
suite tiene ya el icono del programa: el talud rocoso como bloque, con una cuña
verde separándose de la cara, en el verde pátina de la suite (la regla de la
familia: los programas 3D se dibujan como el terreno en bloque). Esta spec lo
lleva al programa, como hizo OGR Data en su spec 036.

## Usuarios / actores

- Quien usa OGR SupraBlock en el escritorio con otros programas de la suite
  abiertos a la vez.

## Historias de usuario

- H1: Como usuario quiero reconocer la ventana de OGR SupraBlock en la barra de
  tareas y en Alt+Tab, para no confundirla con otra ventana de Python ni con
  otro programa de la suite.

## Requisitos funcionales (EARS)

- **RF-1** (ubicuo): EL SISTEMA llevará en el paquete instalable el juego de
  iconos de OGR SupraBlock de la suite: PNG de 16, 20, 24, 32, 40, 48, 64, 96,
  128, 256 y 512 px, el `.ico` de Windows y el SVG maestro, sin modificarlos.
- **RF-2** (ubicuo): EL SISTEMA dibujará el icono a 16, 24 y 32 px con sus
  másteres ajustados a píxel, no con el dibujo grande reducido.
- **RF-3** (ubicuo): EL SISTEMA mostrará el icono en todas sus ventanas de
  proyecto y en sus diálogos, también cuando la ventana se cree sin pasar por
  `python -m ogr_suprablock` (un script, los tests).
- **RF-4** (opcional): DONDE el sistema operativo sea Windows, EL SISTEMA se
  presentará en la barra de tareas con identidad propia
  (`OpenGeoRock.OGRSupraBlock`), con su icono y no con el de Python; SI no
  puede fijarla, ENTONCES arrancará igual, con el icono de Python en la barra
  de tareas.

## Requisitos no funcionales

- Sin dependencias nuevas; sin llamadas de red.
- Los iconos se copian tal cual: su fuente y su historia están en el README de
  la carpeta de iconos de la suite (no se versiona aquí).
- Reglas 4 y 9: los archivos nuevos llevan la cabecera; las imágenes no llevan
  metadatos con nombres prohibidos (lo mira `test_rules.py`).

## UX

No añade textos, menús ni ajustes (reglas 2, 3 y 7 sin cambios). El icono no se
puede apagar: no es un ajuste.

## Casos límite

- Pantallas con escala de 125 a 200 %: Qt elige el PNG más cercano por tamaño
  físico (por eso se llevan todos los tamaños).
- Linux y macOS: sin identidad de barra de tareas (RF-4 no aplica); el icono de
  la ventana sí.
- Varios proyectos abiertos en el mismo proceso (spec 001): todas sus ventanas
  con el mismo icono y agrupadas en un solo botón de la barra de tareas.

## Fuera de alcance

- El ejecutable y los instaladores: spec 021.
- Un icono propio para los documentos `.ogrsb` distinto del programa.
- Cambiar el dibujo del icono: es de la carpeta de iconos de la suite.

## Criterios de finalización

- Todos los RF con su test en verde y la suite entera en verde.
- Demostración: el programa abierto en Windows muestra el icono en la barra de
  título y en la barra de tareas.

## Dudas abiertas

Ninguna.
