# Stack y convenciones

> Decisiones de la propietaria del 2026-12-06. El detalle y las alternativas
> están en la de OGR-CoreBlock (`../../CoreBlock/OGR-CoreBlock/spec/constitution/tech-stack.md`).

| Decisión | Estado |
|---|---|
| Todo Python 3.11+ (ADR-0001 de OGR-CoreBlock) | decidido |
| Núcleo de bloques: `ogr-coreblock[gui]` por etiqueta; nunca `ogr-core` | decidido |
| Apariencia común de OGR-GUI (`ogr-gui`), que llega por OGR-CoreBlock: el programa no fija su etiqueta (opción A, 2026-12-06) | decidido |
| 3D con VTK (pyvista/pyvistaqt), por los widgets de `ogr_coreblock.ui` | decidido |
| Gráficas con matplotlib | decidido (2026-12-06) |
| Capas `core → api → {gui, mcp_server}`, núcleo sin Qt | decidido |
| Servidor MCP con el SDK `mcp` (extra `[mcp]`) | propuesta (como OGR Data y OGR Slip2D) |
| Formato de proyecto JSON, extensión `.ogrsb`, con los resultados | decidido (2026-12-06) |
| Interfaz en inglés y español | decidido |
| Unidades por defecto: Sistema Internacional (kN, kPa, m, kN/m³), las mismas en los dos programas | decidido (2026-12-06) |
| Runner propio `tests/_runner.py`, sin pytest | decidido |
| Licencia AGPL-3.0-or-later; metodología SDD | decidido |

## OGR-CoreBlock que necesita

0.1.0 para las specs 004 y 005; 0.2.0 para 006–010; 0.3.0 para 011–014 (roadmap de OGR-CoreBlock).
