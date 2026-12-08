# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spanish of the messages of the core (``core/messages.py``; specs 001 and 002)."""

ES: dict[str, str] = {
    # reading a project file
    "The file is not valid JSON: {detail}": "El fichero no es JSON válido: {detail}",
    "The file is not UTF-8 text": "El fichero no es texto UTF-8",
    "The file is not an OGR SupraBlock project": "El fichero no es un proyecto de OGR SupraBlock",
    "The file is of format version {found}, later than this program's {current}: open it with a later "
    "OGR SupraBlock": "El fichero es de la versión {found} del formato, posterior a la {current} de este "
                      "programa: ábrelo con un OGR SupraBlock más reciente",
    "There is no conversion from format version {found}": "No hay conversión desde la versión {found} del formato",
    "Converted from format {old} to {new}; it will be saved in {new}":
        "Convertido del formato {old} al {new}; se guardará en el {new}",
    "{name} cannot be opened: {reason}": "{name} no se puede abrir: {reason}",
    "{name} cannot be saved: {reason}": "{name} no se puede guardar: {reason}",
    "{name} has changed on disk since it was opened or saved":
        "{name} ha cambiado en el disco desde que se abrió o se guardó",
    "{path}: this version does not know this field (a later version of the format, or a mistake)":
        "{path}: esta versión no conoce este campo (una versión posterior del formato, o un error)",
    "{path}: the field is missing": "{path}: falta el campo",
    "{path}: expected {expected}, found {found}": "{path}: se esperaba {expected} y hay {found}",
    "{path}: the value must be a finite number, not {found}": "{path}: el valor debe ser un número finito, no {found}",
    "{path}: «{found}» is not one of: {allowed}": "{path}: «{found}» no es ninguno de: {allowed}",
    "{path}: the format version must be a whole number from 1, not {found}":
        "{path}: la versión del formato debe ser un número entero desde 1, no {found}",
    # ranges of the data (spec 002)
    "{path}: the value must be from {low} to {high}, not {found}":
        "{path}: el valor debe estar entre {low} y {high}, no {found}",
    "{path}: the value must be greater than {low} and less than {high}, not {found}":
        "{path}: el valor debe ser mayor que {low} y menor que {high}, no {found}",
    "{path}: the value must be greater than 0, not {found}": "{path}: el valor debe ser mayor que 0, no {found}",
    "{path}: the value must be 0 or greater, not {found}": "{path}: el valor debe ser 0 o mayor, no {found}",
    "{path}: expected {count} numbers, found {found}": "{path}: se esperaban {count} números y hay {found}",
    # the slope (spec 002)
    "The slope face and the upper face are parallel: they have no crest and do not form a slope":
        "La cara del talud y la cara superior son paralelas: no tienen cresta y no forman un talud",
    "The slope face rises from the crest: the upper face dips more than the slope face in its direction, and "
    "the two faces do not form a slope":
        "La cara del talud sube desde la cresta: la cara superior buza más que la cara del talud en su "
        "dirección y las dos caras no forman un talud",
    # what a value is (the fields of the message above)
    "an object": "un objeto",
    "a list": "una lista",
    "a text": "un texto",
    "true or false": "verdadero o falso",
    "a whole number": "un número entero",
    "a number": "un número",
    # settings
    "{path}: at least one analysis must be active": "{path}: al menos un análisis debe estar activo",
    # the calculation
    "{analysis}: the calculation failed: {reason}": "{analysis}: el cálculo ha fallado: {reason}",
    "The calculation was cancelled: the results shown are out of date":
        "Se ha cancelado el cálculo: los resultados que se ven no corresponden al modelo",
    "{analysis}: analysis disabled in the project settings":
        "{analysis}: análisis desactivado en los ajustes del proyecto",
    # the API
    "There is no open project «{project_id}»": "No hay ningún proyecto abierto «{project_id}»",
    "The project has unsaved changes": "El proyecto tiene cambios sin guardar",
    "The project has never been saved: give a path": "El proyecto no se ha guardado nunca: indica una ruta",
    "There is nothing to undo": "No hay nada que deshacer",
    "There is nothing to redo": "No hay nada que rehacer",
    "There is no step {index} in the history": "No hay ningún paso {index} en el historial",
    "There is no operation «{name}»": "No hay ninguna operación «{name}»",
}
