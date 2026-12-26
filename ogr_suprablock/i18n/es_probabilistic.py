# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spanish of the probabilistic analysis (spec 012): the messages, the settings, the distributions, the summary, the
orders and the views."""

ES: dict[str, str] = {
    # the messages of the core
    "{path}: «{found}» does not take a distribution": "{path}: «{found}» no admite distribución",
    "the distribution is not defined with this mean ({name})": "la distribución no se define con esta media ({name})",
    "this distribution needs a mean greater than 0": "esta distribución necesita una media mayor que 0",
    "the standard deviation must be greater than 0": "la desviación estándar debe ser mayor que 0",
    # review R01-26
    "The processes of the calculation run again the script that started it ({script}), which does not keep its code "
    "under «if __name__ == \"__main__\":»: the samples were computed in this process, one after another":
        "Los procesos del cálculo vuelven a ejecutar el script que lo empezó ({script}), que no tiene su código bajo "
        "«if __name__ == \"__main__\":»: las muestras se han calculado en este proceso, una tras otra",
    "A process of the calculation stopped ({reason}): its samples were computed in this process":
        "Un proceso del cálculo se ha parado ({reason}): sus muestras se han calculado en este proceso",
    "with this mean the mode of the triangular falls outside its limits":
        "con esta media la moda de la triangular cae fuera de sus límites",
    "the mean and the deviation define no beta between its limits":
        "la media y la desviación no definen una beta entre sus límites",
    "there is no probability between its limits": "no hay probabilidad entre sus límites",
    "a relative limit cannot be negative": "un límite relativo no puede ser negativo",
    "its parameters must be finite numbers": "sus parámetros deben ser números finitos",
    "The distribution of {variable} is not valid: {reason}": "La distribución de {variable} no es válida: {reason}",
    "{path}: the number of samples must be a whole number from 1 to {most}, not {found}":
        "{path}: el número de muestras debe ser un entero de 1 a {most}, no {found}",
    "{path}: the seed must be a whole number from 0, not {found}":
        "{path}: la semilla debe ser un entero desde 0, no {found}",
    "No datum has a distribution that varies: every sample is the deterministic model":
        "Ningún dato tiene una distribución que varíe: cada muestra es el modelo determinista",
    "No sample forms a block: {reason}": "Ninguna muestra forma bloque: {reason}",
    "Only in a deterministic analysis": "Solo en análisis determinista",
    "The analysis is not probabilistic": "El análisis no es probabilístico",
    "{analysis}: there is no probabilistic result of the model": "{analysis}: no hay resultado probabilístico del modelo",
    "Give a cap of the factor of safety or ask for none (uncapped), not both":
        "Da un tope del factor de seguridad o pide que no haya (uncapped), no las dos cosas",
    "There is no sample {sample}: the samples go from 1 to {samples}":
        "No hay muestra {sample}: las muestras van de 1 a {samples}",
    "Joint property «{name}» · {what}": "Propiedad de junta «{name}» · {what}",
    # review R02-19: the random shear strength of a joint property
    "Random variables:": "Variables aleatorias:",
    "Parameters of the strength model": "Parámetros del modelo de resistencia",
    "The shear strength": "La resistencia a corte",
    "Distribution of the shear strength:": "Distribución de la resistencia a corte:",
    "Coefficient of variation:": "Coeficiente de variación:",
    "Coefficient of variation": "Coeficiente de variación",
    "Only when the shear strength is random": "Solo cuando la resistencia a corte es aleatoria",
    "With «The shear strength», each sample multiplies the strength of the model, with its mean parameters, by one random "
    "factor of mean 1. The waviness keeps its own distribution and the tensile strength does not change. Typical "
    "coefficients of variation: 0.15 to 0.35 (Miller, Girard and McHugh, 2000).":
        "Con «La resistencia a corte», cada muestra multiplica la resistencia del modelo, con sus parámetros medios, por un "
        "factor aleatorio de media 1. La ondulación conserva su distribución y la resistencia a tracción no cambia. "
        "Coeficientes de variación típicos: 0,15 a 0,35 (Miller, Girard y McHugh, 2000).",
    "Its shear strength is random: choose the parameters in «Random Variables» to use it":
        "Su resistencia a corte es aleatoria: elige los parámetros en «Variables aleatorias» para usarlo",
    "The shear strength of {names} is random, not its parameters: it is changed in «Joints > Properties…», «Random "
    "Variables».":
        "En {names} lo aleatorio es la resistencia a corte, no sus parámetros: se cambia en «Juntas > Propiedades…», "
        "«Variables aleatorias».",
    "Joint set «{name}» · spacing": "Familia «{name}» · espaciado",  # review R01-31, RF-1
    "Point load {number} · magnitude": "Carga puntual {number} · magnitud",
    "Joint {number} · {what}": "Junta {number} · {what}",
    "Basal joint B{row} · {what}": "Junta basal B{row} · {what}",
    # the window
    "{distribution}, σ = {deviation}": "{distribution}, σ = {deviation}",
    "3σ": "3σ",
    "Analysis type:": "Tipo de análisis:",
    "Deterministic": "Determinista",
    "Probabilistic": "Probabilístico",
    "Sampling method:": "Método de muestreo:",
    "Sampling method": "Método de muestreo",
    "Latin Hypercube": "Hipercubo latino",
    "Monte Carlo": "Montecarlo",
    "Number of samples:": "Número de muestras:",
    "Random numbers:": "Números aleatorios:",
    "Constant seed:": "Semilla constante:",
    "Variable seed based on time": "Semilla variable según la hora",
    "With the same seed and the same data the analysis gives the same results; the seed used is kept with them, "
    "also when it is variable.": "Con la misma semilla y los mismos datos el análisis da los mismos resultados; la "
                                 "semilla usada se guarda con ellos, también cuando es variable.",
    "Only in a probabilistic analysis: choose it in «Analysis type»":
        "Solo en análisis probabilístico: elígelo en «Tipo de análisis»",
    "Only in a probabilistic analysis: choose it in «Project Settings > Statistics»":
        "Solo en análisis probabilístico: elígelo en «Ajustes del proyecto > Estadística»",
    "The seed is taken from the clock at each calculation": "La semilla se toma del reloj en cada cálculo",
    "Statistics": "Estadística",
    "Many samples": "Muchas muestras",
    "{samples} samples may take about {minutes} minutes for each failure. Compute them?":
        "{samples} muestras pueden tardar unos {minutes} minutos por rotura. ¿Calcularlas?",
    "{samples} samples may take about 1 minute for each failure. Compute them?":  # review R01-23, RF-3
        "{samples} muestras pueden tardar alrededor de 1 minuto por rotura. ¿Calcularlas?",
    "Statistical distribution": "Distribución estadística",
    "Magnitude distribution": "Distribución de la magnitud",
    "Force magnitude": "Magnitud de la fuerza",
    "Joint Statistics": "Estadística de juntas",
    "Joint Statistics…": "Estadística de juntas…",
    # review R01-31, RF-4: the table of the bolts
    "Bolt Statistics…": "Estadística de bulones…",
    "Bolt Statistics": "Estadística de bulones",
    "The distributions of the capacities of every bolt property in use, in one table":
        "Las distribuciones de las capacidades de cada propiedad de bulón en uso, en una tabla",
    "The variables of the bolt properties in use. The mean is the value of each parameter, given in «Support > Bolt "
    "Properties…»; the minimum and the maximum are relative to it. A value reaches every bolt of its property.":
        "Las variables de las propiedades de bulón en uso. La media es el valor de cada parámetro, que se da en "
        "«Sostenimiento > Propiedades de bulón…»; el mínimo y el máximo son relativos a ella. Un valor llega a todos "
        "los bulones de su propiedad.",
    "Give it in «Support > Bolt Properties…»": "Se da en «Sostenimiento > Propiedades de bulón…»",
    "No bolt property in use has a parameter that can vary: give a pattern or a spot bolt a property that is not "
    "user-defined":
        "Ninguna propiedad de bulón en uso tiene un parámetro que pueda variar: da a una malla o a un bulón suelto una "
        "propiedad que no sea definida por el usuario",
    "The distributions of the parameters of every joint property, in one table":
        "Las distribuciones de los parámetros de todas las propiedades de junta, en una tabla",
    "The variables of the joint properties. The mean is the value of each parameter, given in «Joints > "
    "Properties…»; the minimum and the maximum are relative to it.":
        "Las variables de las propiedades de junta. La media es el valor de cada parámetro, dado en «Juntas > "
        "Propiedades…»; el mínimo y el máximo son relativos a ella.",
    "Joint property": "Propiedad de junta",
    "Parameter": "Parámetro",
    "Distribution": "Distribución",
    "Mean": "Media",
    "Std. Dev.": "Desv. est.",
    "Rel. min": "Mín. rel.",
    "Rel. max": "Máx. rel.",
    "Both relative limits three standard deviations from the mean":
        "Los dos límites relativos a tres desviaciones estándar de la media",
    "Give it in «Joints > Properties…»": "Dalo en «Juntas > Propiedades…»",
    "{field}: write numbers in the deviation and the limits": "{field}: escribe números en la desviación y los límites",
    "Critical toppling joint: {joint}, of sample {sample}": "Junta de vuelco crítica: {joint}, de la muestra {sample}",
    "{analysis} PF (FS < {design}): {probability}": "{analysis} PR (FS < {design}): {probability}",
    "{title}; of the blocks formed: {probability}": "{title}; de los bloques formados: {probability}",  # R01-08
    "{analysis}: 0 valid blocks of {generated} generated": "{analysis}: 0 bloques válidos de {generated} generados",
    "{title} (mean block)": "{title} (bloque medio)",
    "Show the probability of failure as a percentage": "Mostrar la probabilidad de rotura en tanto por ciento",
    "Show Mean FS Block": "Ver el bloque de FS medio",
    "Show the block of the means of the data, the deterministic model of a probabilistic analysis":
        "Muestra el bloque de las medias de los datos, el modelo determinista de un análisis probabilístico",
    "Probabilistic Summary": "Resumen probabilístico",
    "Probabilistic Summary…": "Resumen probabilístico…",
    "Probability of failure, counts, statistics of the factor of safety and reliability index of each failure":
        "Probabilidad de rotura, recuentos, estadísticas del factor de seguridad e índice de fiabilidad de cada rotura",
    "Probability of failure (FS < {design}, failed / generated)":
        "Probabilidad de rotura (FS < {design}, fallan / generados)",  # R01-08, RF-4
    "Probability of sliding (failed / valid)": "Probabilidad de deslizamiento (fallan / válidos)",
    "Blocks generated": "Bloques generados",
    "Valid blocks": "Bloques válidos",
    "Invalid blocks": "Bloques inválidos",
    "Failed blocks": "Bloques que fallan",
    "Stable blocks": "Bloques estables",
    "Stable without limit": "Estables sin límite",
    "Mean FS": "FS medio",
    "Standard deviation of FS": "Desviación estándar del FS",
    "Minimum FS": "FS mínimo",
    "Maximum FS": "FS máximo",
    # review R02-09
    "Cap of the FS in the statistics": "Tope del FS en las estadísticas",
    "Factors that take the cap": "Factores que toman el tope",
    "Only for the wedge and the planar failure: the search of the toppling has its own limit":
        "Solo para la cuña y la plana: la búsqueda del vuelco tiene su propio límite",
    "Reliability index (normal)": "Índice de fiabilidad (normal)",
    "Reliability index (lognormal)": "Índice de fiabilidad (lognormal)",
    "Samples": "Muestras",
    "Seed used": "Semilla usada",
    "Statistics with the factor of safety capped at": "Estadísticas con el factor de seguridad recortado a",
    "There is no probabilistic result of the model: compute it first":
        "No hay resultado probabilístico del modelo: calcúlalo primero",
    "With a basal joint, a pair of joints may form several wedges: it counts once per sample, with the least of their "
    "factors of safety, and so fails once however many of them do.":
        "Con junta basal, un par de juntas puede formar varias cuñas: cuenta una vez por muestra, con el menor de sus "
        "factores de seguridad, y por eso falla una sola vez aunque fallen varias.",
    "The blocks generated are every combination of joints of every sample. With a cap, the greater factors of safety and "
    "those of the blocks stable without limit count as the cap in the mean, the deviation, the maximum and the "
    "reliability indices; without it, the latter are left out. The probabilities do not change.":
        "Los bloques generados son todas las combinaciones de juntas de todas las muestras. Con el tope, los factores de "
        "seguridad mayores y los de los bloques estables sin límite cuentan como el tope en la media, la desviación, el "
        "máximo y los índices de fiabilidad; sin él, los de estos últimos quedan fuera. Las probabilidades no cambian.",
    "Wedge: samples": "Cuña: muestras",
    "Planar: samples": "Plana: muestras",
    "Toppling: samples": "Vuelco: muestras",
    "Sample": "Muestra",
}
