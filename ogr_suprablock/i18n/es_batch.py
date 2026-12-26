# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spanish of the batch calculation (spec 017): its files, its states and its dialog."""

ES: dict[str, str] = {
    # the states of a project of the batch (api/ops/batch.py)
    "Computed": "Calculado",
    "Calculation failed": "Cálculo fallido",
    "Not opened": "No se abrió",
    "Not written": "No se escribió",
    "Not computed": "No calculado",
    "Duplicate": "Repetido",
    # the files it writes
    "Project": "Proyecto",
    "Project File": "Fichero del proyecto",
    "State": "Estado",
    "Bolt Pattern Spacing": "Espaciado de la malla",  # R03-04
    "Results File": "Fichero de resultados",
    "Warnings": "Avisos",
    "{failure}: Minimum Factor of Safety": "{failure}: factor de seguridad mínimo",
    "{failure}: Critical Block": "{failure}: bloque crítico",
    "{failure}: Probability of Failure": "{failure}: probabilidad de rotura",
    "N/A": "N/A",
    "batch summary": "resumen del lote",
    "{name} results": "{name} resultados",
    "Batch Compute": "Cálculo por lotes",
    # the action and its dialog (gui/batch_dialog.py)
    "Batch Compute…": "Cálculo por lotes…",
    "Compute several saved projects and write their results to Excel or CSV, without changing them":
        "Calcula varios proyectos guardados y escribe sus resultados en Excel o CSV, sin cambiarlos",
    "Each project of the queue is computed apart and is not changed: its results, a sheet or a section per failure "
    "with a row per block, go to the folder of the results, with a summary of every project.":
        "Cada proyecto de la cola se calcula aparte y no se cambia: sus resultados, una hoja o una sección por rotura "
        "con una fila por bloque, van a la carpeta de resultados, con un resumen de todos los proyectos.",
    "Queue:": "Cola:",
    "Add Projects…": "Añadir proyectos…",
    "Add Folder…": "Añadir carpeta…",
    "Clear": "Vaciar",
    # review R02-23, RF-10
    "Path:": "Ruta:",
    "Write or paste the path of a folder or a project": "Escribe o pega la ruta de una carpeta o de un proyecto",
    "It is not a folder nor a project (.ogrsb)": "No es una carpeta ni un proyecto (.ogrsb)",
    "Results format:": "Formato de los resultados:",
    "Results folder:": "Carpeta de los resultados:",
    "Browse…": "Examinar…",
    "Open Results Folder": "Abrir la carpeta de resultados",
    "Completed:": "Terminados:",
    "Warnings:": "Avisos:",
    "{folder} (its projects)": "{folder} (sus proyectos)",
    "Add projects or a folder to the queue": "Añade proyectos o una carpeta a la cola",
    "Choose the folder of the results": "Elige la carpeta de los resultados",
    "Choose the projects to take out of the queue": "Elige los proyectos que quitar de la cola",
    "The queue is empty": "La cola está vacía",
    "Compute first": "Calcula primero",
    "Add Projects": "Añadir proyectos",
    "Add Folder": "Añadir carpeta",
    "Results Folder": "Carpeta de los resultados",
    "Summary: {path}": "Resumen: {path}",
    "Excel workbook (.xlsx)": "Libro de Excel (.xlsx)",
    "CSV text (.csv)": "Texto CSV (.csv)",
    "Batch Results": "Resultados del lote",
}
