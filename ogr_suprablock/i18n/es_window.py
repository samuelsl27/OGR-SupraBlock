# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spanish of the window: menus, actions, tool bar, status bar and questions (spec 001)."""

ES: dict[str, str] = {
    # menus (RF-31)
    "File": "Archivo",
    "Edit": "Editar",
    "View": "Ver",
    "Slope": "Talud",
    "Joints": "Juntas",
    "Loading": "Cargas",
    "Support": "Sostenimiento",
    "Results": "Resultados",
    "Window": "Ventana",
    "Help": "Ayuda",
    "Main": "Principal",
    # actions and what they do (RF-17)
    "New": "Nuevo",
    "Create the default project in a new window": "Crea el proyecto por defecto en una ventana nueva",
    "Open…": "Abrir…",
    "Open": "Abrir",
    "Open a project file": "Abre un fichero de proyecto",
    "Open Recent": "Abrir reciente",
    "No recent files": "Ningún fichero reciente",
    "No project has been opened or saved yet": "Todavía no se ha abierto ni guardado ningún proyecto",
    "«{name}» is no longer there: taken off the list": "«{name}» ya no está: se quita de la lista",
    "Open File Location": "Abrir la carpeta del fichero",
    "Open the folder of the project's file in the file explorer":
        "Abre en el explorador la carpeta del fichero del proyecto",
    "The project has never been saved: it has no folder yet":
        "El proyecto no se ha guardado nunca: todavía no tiene carpeta",
    "Save": "Guardar",
    "Save the project": "Guarda el proyecto",
    "Save As…": "Guardar como…",
    "Save the project in another file": "Guarda el proyecto en otro fichero",
    "Saved {name}": "Guardado {name}",
    "Close this project": "Cierra este proyecto",
    "Preferences…": "Preferencias…",
    "Language and theme of the program": "Idioma y tema del programa",
    "Exit": "Salir",
    "Close every project and leave the program": "Cierra todos los proyectos y sale del programa",
    "Undo": "Deshacer",
    "Undo: {step}": "Deshacer: {step}",
    "Undo the last change of the model": "Deshace el último cambio del modelo",
    "Redo": "Rehacer",
    "Redo: {step}": "Rehacer: {step}",
    "Redo the change undone last": "Rehace el último cambio deshecho",
    "History…": "Historial…",
    "Every change of the model, to go back to any of them": "Todos los cambios del modelo, para volver a cualquiera",
    "The model has not been changed yet": "Todavía no se ha cambiado el modelo",
    "Toolbar": "Barra de herramientas",
    "Show or hide the toolbar": "Muestra u oculta la barra de herramientas",
    "Dark Theme": "Tema oscuro",  # review R02-25, RF-2
    "Dark or light theme, in every window of the program": "Tema oscuro o claro, en todas las ventanas del programa",
    "Status Bar": "Barra de estado",
    "Show or hide the status bar": "Muestra u oculta la barra de estado",
    "Compute": "Calcular",
    "Compute the results that do not belong to the model":
        "Calcula los resultados que no corresponden al modelo",
    "The results already belong to the model": "Los resultados ya corresponden al modelo",
    "There is no analysis to compute yet": "Todavía no hay ningún análisis que calcular",
    "Auto Compute": "Cálculo automático",
    "Compute again after every change of the model": "Vuelve a calcular después de cada cambio del modelo",
    "Project Settings…": "Ajustes del proyecto…",
    "Units and analyses of the project": "Unidades y análisis del proyecto",
    "About OGR SupraBlock": "Acerca de OGR SupraBlock",
    "The versions of the program and of its parts, its author and its licence":
        "Las versiones del programa y de sus partes, su autor y su licencia",
    # decision 47: the dialog «About» and its link
    "Opening in your browser: {url}": "Se abre en el navegador: {url}",
    "No browser could be opened; the address is {url}":
        "No se ha podido abrir ningún navegador; la dirección es {url}",
    "OpenGeoRock suite": "Suite OpenGeoRock",
    "Version": "Versión",
    "Core": "Núcleo",
    "Interface": "Interfaz",
    "Licence": "Licencia",
    "Institution": "Institución",
    "Website": "Sitio web",
    "OGR SupraBlock is an open-source program for the stability of rock slopes against planar, wedge and toppling "
    "failure, computed together on one model of the slope and its joints. It is part of OpenGeoRock, a suite of "
    "geotechnical programs.":
        "OGR SupraBlock es un programa de código abierto para la estabilidad de taludes rocosos frente a rotura plana, en "
        "cuña y por vuelco, calculadas a la vez sobre un mismo modelo del talud y de sus juntas. Forma parte de "
        "OpenGeoRock, una suite de programas geotécnicos.",
    "© 2026 Samuel Sáez López. Released under the GNU Affero General Public License v3.0 or later.":
        "© 2026 Samuel Sáez López. Publicado con la licencia GNU Affero General Public License v3.0 o posterior.",
    "You may use it freely, also for professional engineering work. If you modify it and let others use your version "
    "remotely over a network, you must offer them its source.":
        "Se puede usar libremente, también para trabajo profesional de ingeniería. Quien lo modifique y deje que otros "
        "usen su versión a distancia por una red tiene que ofrecerles su código.",
    "There is no warranty of any kind: check the results against independent calculations before relying on them.":
        "No hay garantía de ningún tipo: los resultados deben comprobarse con cálculos independientes antes de basar "
        "nada en ellos.",
    "Bring this project's window to the front": "Trae al frente la ventana de este proyecto",
    # the title and the status bar (RF-32)
    "{name}[*] — OGR SupraBlock": "{name}[*] — OGR SupraBlock",
    "Ready": "Listo",
    "Computing…": "Calculando…",
    "Computing": "Calculando",
    "Results not computed": "Resultados sin calcular",
    # review R01-36: the warnings of the calculation, counted when they do not fit, and their list
    "{count} warnings": "{count} avisos",
    "Click to see every warning of the calculation": "Pulse para ver todos los avisos del cálculo",
    "Calculation Warnings…": "Avisos del cálculo…",
    "Every warning of the last calculation, in a list": "Todos los avisos del último cálculo, en una lista",
    "The calculation has given no warning": "El cálculo no ha dado ningún aviso",
    "Calculation Warnings": "Avisos del cálculo",
    "{quantity}: {unit}": "{quantity}: {unit}",
    # the questions (RF-11, RF-15)
    "Unsaved changes": "Cambios sin guardar",
    "«{name}» has changes that are not saved.": "«{name}» tiene cambios sin guardar.",
    "Don't Save": "No guardar",
    "File changed on disk": "Fichero cambiado en el disco",
    "«{name}» has changed on disk since it was opened or saved. Saving now would replace those changes.":
        "«{name}» ha cambiado en el disco desde que se abrió o se guardó. Guardar ahora sustituiría esos "
        "cambios.",
    "Overwrite": "Sobrescribir",
    "OGR SupraBlock projects (*.ogrsb)": "Proyectos de OGR SupraBlock (*.ogrsb)",
    "Open Project": "Abrir proyecto",
    "Save Project As": "Guardar proyecto como",
}
