# Guía de interfaz de OGR SupraBlock

> Borrador (2026-12-06), pendiente de aprobación de la propietaria.

La guía de interfaz de los programas de bloques es la de OGR-CoreBlock
(`../../CoreBlock/OGR-CoreBlock/spec/constitution/guia-de-interfaz.md`): sus
fuentes, sus principios B1–B12, lo que no se hace y su lista por pieza. Sobre
ella, la base común de la suite es la de OGR-GUI
(`spec/constitution/referencias-de-diseno.md` de ese repositorio). No se
copian aquí para que no se separen.

## Las fuentes

Las mismas ocho de la suite, citadas y enlazadas en las dos guías anteriores:
[Laws of UX](https://lawsofux.com/articles/) ·
[Fluent 2](https://fluent2.microsoft.design/) ·
[Checklist Design](https://www.checklist.design/) ·
[Autodesk HIG](https://github.com/Autodesk/hig) ·
[Humane by Design](https://humanebydesign.com/) ·
[Growth.Design](https://growth.design/psychology) ·
[GoodUI](https://goodui.org/) ·
[Deceptive Patterns](https://deceptive.design/).

## Lo propio de este programa

- Las tres roturas se ven a la vez en la vista principal (tres vistas 3D) y cada una tiene su ventana con vista 3D y sección 2D acotada.
- La barra de estado da el FS mínimo (o la probabilidad de rotura) de cada rotura, con su icono.
- La tabla de resultados tiene una fila por bloque o combinación de juntas, destaca la crítica y exporta a CSV; la vista dibuja la fila elegida.
- La estereográfica es una pestaña con cada orientación etiquetada con la rotura que la usa y si falla.
- La geometría del talud se edita con una figura explicativa al lado (ángulos y cotas).

## Lista

La «Lista por pieza» de OGR-CoreBlock y la de OGR-GUI; cada spec de interfaz
copia las dos en su sección UX y las marca al validar.
