# Misión

> Borrador (2026-12-06), pendiente de aprobación de la propietaria.

OGR SupraBlock es el programa de la suite OpenGeoRock para el análisis de
estabilidad de **taludes rocosos** frente a rotura **plana**, en **cuña** y por **vuelco**, calculadas a la vez sobre un único modelo de talud y familias de juntas, con agua, cargas, sismo, sostenimiento, análisis de sensibilidad, probabilístico, persistencia y diseño de banco.

Toma como referencia de comportamiento el programa comercial evaluado el
2026-12-06 (análisis privado en `../Referencias/`): iguala lo que hace y evita
lo que el análisis señala como mejorable (lecturas en ese análisis). Lo que es
común con el otro programa de bloques lo calcula OGR-CoreBlock.

## Objetivos

1. Un **modelo único** de talud (cara, cara superior, berma, base para vuelco, grieta de tracción) y de familias de juntas con varias orientaciones cada una (specs 002, 003).
2. Las **tres roturas a la vez**: cuña (tetraédrica, pentaédrica, junta basal), plana y vuelco (de bloques y por flexión), con su FS, su modo y sus fuerzas (specs 004–006).
3. **Agua, cargas y sismo, sostenimiento** (bulones en malla o sueltos, gunita, optimización) (specs 007–009).
4. **Resultados a la vista**: las tres vistas a la vez, ventana 3D/2D de cada análisis, tabla de bloques, estereográfica con lo que falla, informe (specs 010, 016).
5. **Sensibilidad, probabilístico, persistencia y diseño de banco**, con sus gráficas (specs 011–014).
6. **API, servidor MCP y cálculo por lotes** (spec 017).

## No objetivos

Taludes de suelo o de roca con superficie de rotura curva (eso es OGR Slip2D); caída de bloques (trayectorias); tensión-deformación (OGR FEM2D); análisis 3D de taludes de forma general.

## Principios y UX

Los principios son los de OGR-CoreBlock
(`../../CoreBlock/OGR-CoreBlock/spec/constitution/principles.md`), más los de
[`principles.md`](principles.md). La guía de interfaz es la de Block, concretada
en [`guia-de-interfaz.md`](guia-de-interfaz.md).
