# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The regression of a scatter plot and the curves drawn over a histogram (spec 014, RF-8 to RF-11; plan, «El ajuste
elige entre las D del núcleo», «Regresión por mínimos cuadrados»).

- :func:`regression`: the least-squares line y = α + βx and Pearson's correlation coefficient of the finite pairs:
  β = Sxy/Sxx, α = ȳ − βx̄, r = Sxy/√(Sxx·Syy) (Montgomery and Runger, *Applied Statistics and Probability for
  Engineers*, ch. 11).
- :func:`chosen_fit`: the best fitted distribution among the candidates asked. OGR-CoreBlock 010 (``best_fit``) gives
  the Kolmogorov-Smirnov D of its seven candidates with the mean, the standard deviation, the minimum and the maximum of
  the sample (Hoek 2007, ch. 8; Massey 1951); here the least D of the candidates asked is taken (the first of a tie, in
  the core's order). No statistic is computed here.
- :func:`curve`: a density of OGR-CoreBlock 010 (``distribution_density``) in the scale of the bars of a histogram:
  pdf × scale, the scale being the number of values times the width of an interval (or the width alone for the
  relative frequency), so that the area under the curve is that of the bars.
- :func:`empirical_cumulative`: the empirical distribution function of the values (review R01-13, RF-1): at each
  distinct value, the proportion of the values with one that do not pass it, F(x) = #{v ≤ x}/n (the empirical
  distribution function on which the statistic D of Kolmogorov-Smirnov of the fit is measured; Massey 1951). The
  infinite values (blocks stable without limit) count in n and are not drawn, so that just below the design factor of
  safety the curve is the probability of sliding of spec 012 (failed / valid).
- :func:`fs_view`: the upper end of the range of the factor of safety a chart shows at first (review R01-13, RF-2): the
  outer fence of Tukey, Q3 + 3·IQR (Tukey, *Exploratory Data Analysis*, 1977: the values beyond it are «far
  out»), never below twice the design factor of safety, so that no block that fails nor any near the design factor is
  out of view; only when some value is beyond it.

Units: the values, the parameters and the abscissae in the internal unit of the variable; α in that of y, β in that of
y over that of x; r, D and the curves of counts without unit.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import Sequence

import numpy as np

#: the candidates of the fit, by their key, in the order of OGR-CoreBlock 010 (decision 3)
CANDIDATES = ("normal", "uniform", "triangular", "beta", "exponential", "lognormal", "gamma")
#: the points of a curve
POINTS = 201


@dataclass(frozen=True)
class Regression:
    alpha: float
    beta: float
    r: float | None
    count: int


def regression(x: np.ndarray, y: np.ndarray) -> Regression | None:
    """The least-squares line of the pairs finite in both; None with fewer than two or all x equal. ``r`` is None when
    all y are equal (its denominator is 0)."""

    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    keep = np.isfinite(x) & np.isfinite(y)
    x, y = x[keep], y[keep]
    if x.size < 2:
        return None
    dx, dy = x - x.mean(), y - y.mean()
    sxx, syy, sxy = float(dx @ dx), float(dy @ dy), float(dx @ dy)
    if not sxx > 0.0:
        return None
    beta = sxy / sxx
    alpha = float(y.mean()) - beta * float(x.mean())
    r = sxy / math.sqrt(sxx * syy) if syy > 0.0 else None
    return Regression(alpha, beta, r, int(x.size))


@lru_cache(maxsize=None)
def _kinds() -> dict:
    from ogr_coreblock.statistics import DISTRIBUTIONS

    return {info.key: kind for kind, info in DISTRIBUTIONS.items()}


@dataclass(frozen=True)
class Fit:
    """A fitted distribution: its ``kind`` (a key of :data:`CANDIDATES`), its four parameters as OGR-CoreBlock 010
    writes them (mean, deviation, relative minimum and maximum) and its statistic D."""

    kind: str
    params: tuple[float, float, float, float]
    statistic: float

    @property
    def mean(self) -> float:
        return self.params[0]

    @property
    def std(self) -> float:
        return self.params[1]

    @property
    def minimum(self) -> float:
        return self.params[0] - self.params[2]

    @property
    def maximum(self) -> float:
        return self.params[0] + self.params[3]


def chosen_fit(values: np.ndarray, candidates: Sequence[str] = CANDIDATES) -> Fit | None:
    """The candidate of least D among ``candidates`` for the finite ``values``; None without finite values, with all
    the values equal (no distribution) or when no candidate asked is defined for them."""

    from ogr_coreblock.statistics import best_fit

    finite = np.asarray(values, dtype=float)
    finite = finite[np.isfinite(finite)]
    if finite.size == 0:
        return None
    found = best_fit(finite)
    if not bool(found.valid[0]) or not float(np.max(finite)) > float(np.min(finite)):
        return None
    statistics = found.statistic[0]
    best = None
    for index, key in enumerate(CANDIDATES):
        d = float(statistics[index])
        if key in candidates and math.isfinite(d) and (best is None or d < best[1]):
            best = (key, d)
    if best is None:
        return None
    params = tuple(float(p) for p in found.params[0])
    return Fit(best[0], params, best[1])


def curve(kind: str, params: Sequence[float], lower: float, upper: float, scale: float,
          points: int = POINTS) -> tuple[list[float], list[float]]:
    """The density of a distribution of ``kind`` (a key of OGR-CoreBlock 010) with ``params`` from ``lower`` to
    ``upper``, times ``scale``; a point where it is not defined is left out."""

    from ogr_coreblock.statistics import distribution_density

    x = np.linspace(float(lower), float(upper), int(points))
    found = distribution_density(np.array([int(_kinds()[kind])]), np.array([list(params)], dtype=float), x)
    pdf = np.asarray(found.pdf, dtype=float).reshape(-1)
    keep = np.isfinite(pdf)
    return [float(v) for v in x[keep]], [float(v) * float(scale) for v in pdf[keep]]


def empirical_cumulative(values: np.ndarray) -> tuple[list[float], list[float]]:
    """The steps of the empirical distribution function of ``values`` (review R01-13, RF-1): the abscissae, the least
    value and then each distinct finite one in order, and the ordinates, 0 at the first and then #{v ≤ x}/n at each,
    n being the values that are not NaN (the infinite ones count and are not drawn). Empty without finite values."""

    found = np.asarray(values, dtype=float).reshape(-1)
    found = found[~np.isnan(found)]
    finite = np.sort(found[np.isfinite(found)])
    if finite.size == 0:
        return [], []
    distinct = np.unique(finite)
    # the count of values not above each distinct one: the index after its last occurrence in the sorted values
    last = np.searchsorted(finite, distinct, side="right")
    total = float(found.size)
    return ([float(distinct[0])] + [float(v) for v in distinct],
            [0.0] + [float(c) / total for c in last])


#: the least number of finite values for which a range is chosen (with fewer, the quartiles say nothing)
VIEW_LEAST = 4
#: the multiple of the interquartile range of the outer fence (Tukey 1977)
FENCE = 3.0
#: the multiple of the design factor of safety the view always shows
DESIGN_SPAN = 2.0


def fs_view(values: np.ndarray, design_fs: float) -> float | None:
    """The upper end of the view of the factors of safety ``values`` (review R01-13, RF-2): max(Q3 + 3·IQR,
    2·``design_fs``) of the finite values, the quartiles by linear interpolation; None when there are fewer than
    :data:`VIEW_LEAST` finite values or none is above it (everything in view)."""

    found = np.asarray(values, dtype=float).reshape(-1)
    finite = found[np.isfinite(found)]
    if finite.size < VIEW_LEAST:
        return None
    q1, q3 = (float(q) for q in np.percentile(finite, [25.0, 75.0]))
    upper = max(q3 + FENCE * (q3 - q1), DESIGN_SPAN * float(design_fs))
    return upper if float(np.max(finite)) > upper else None
