# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R03-01: a given bench width never leaves out the toppling blocks that start on the slope face, however steep it is.

The rule of R02-05 looked only at the rear top corner of the block. With a steep face the crest is almost above the toe,
so the corner of a block at the toe is already behind the crest in plan and, far below it, at more than the bench width
in a straight line: the blocks stopped there and the factor of safety came out too high, on the unsafe side.

The numbers are external (rule 1): the batch results of the program of reference (15 digits), whose name is not written
(rule 9), for tutorial 4 of its toppling program with a steeper face.
"""

from __future__ import annotations

import math
from dataclasses import replace

from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.toppling.analysis import toppling_results
from ogr_suprablock.core.toppling.geometry import GENERATIONS, TopplingSection, toppling_section

from test_toppling_bench_r02_05 import TUTORIAL_4, TUTORIAL_4_JOINTS, _close, _corner


def _steeper(face, bench=8.0):
    return replace(TUTORIAL_4, face=replace(TUTORIAL_4.face, dip=face),
                   upper_face=replace(TUTORIAL_4.upper_face, use_default_bench_width=bench is None,
                                      bench_width=7.5 if bench is None else bench))


def _toppling(slope):
    [toppling] = toppling_results(slope, TUTORIAL_4_JOINTS)["orientations"]
    return toppling


def test_tutorial_4_with_a_steep_face_as_the_reference():
    """RF-1, RF-2: five blocks at the four dips. With the rule before they were 5, 2, 1 and 1, and the last three
    factors of safety 1.193, 1.223 and 1.222."""

    for face, fs, sliding, volume in ((80.0, 0.609691489984344, 372.42299768569, 6662.39260447397),
                                      (82.0, 0.607368382151097, 399.981760060337, 6927.78024901582),
                                      (85.0, 0.604704636767825, 446.29625210691, 7370.34469014469),
                                      (88.0, 0.602785545893103, 500.104540325328, 7880.11838854292)):
        toppling = _toppling(_steeper(face))
        assert toppling["block_count"] == 5 and toppling["bench_truncated"], (face, toppling["block_count"])
        _close(toppling["fs"], fs, 1e-7)  # both programs search the factor: the last digits are of the search
        _close(toppling["volumes"]["total"], volume)
        _close(toppling["volumes"]["sliding"], sliding)


def test_a_narrow_bench_does_not_need_an_almost_vertical_face():
    """RF-1: with benches of 3 and 4 m the blocks were already missing at 68° and 76° (FS 1.027 and 0.849). The factor
    of safety stays by that of the whole slope, which has every block: the ones left out behind the crest push little."""

    for face, bench, before in ((68.0, 3.0, 1.0268), (76.0, 3.0, 0.8488), (76.0, 4.0, 0.8488), (79.0, 4.0, 0.7030)):
        fs, whole = _toppling(_steeper(face, bench))["fs"], _toppling(_steeper(face, None))["fs"]
        assert whole <= fs * (1.0 + 1e-9) and fs <= 1.02 * whole < before, (face, bench, fs, whole)


def test_every_block_that_starts_on_the_face_is_made():
    """RF-1, RF-2: faces of 45° to 89°, benches of 0.5 to 12 m, joints of 55° to 75°, both generations and the straight
    base of the flexure. The blocks are the first ones of the whole slope; the last one, when the bench stops them, has
    its rear joint behind the crest and is the first of those whose corner reaches the bench width."""

    stopped = 0
    for face in (45.0, 60.0, 65.0, 70.0, 75.0, 80.0, 85.0, 89.0):
        for dip in (55.0, 60.0, 65.0, 75.0):
            for spacing in (1.0, 2.4, 5.0):
                for generation in GENERATIONS:
                    for linear in (False, True):
                        whole = _section(_steeper(face, None), dip, spacing, generation, linear)
                        if whole is None:
                            continue
                        for bench in (0.5, 3.0, 8.0, 12.0):
                            section = _section(_steeper(face, bench), dip, spacing, generation, linear)
                            case = (face, dip, spacing, generation, linear, bench)
                            count = len(section.heights)
                            assert section.heights == whole.heights[:count], case
                            if not section.bench_truncated:
                                continue  # stopping after the last block takes nothing out
                            stopped += 1
                            assert count * spacing > section.crest_u, case
                            behind = [i for i in range(count) if (i + 1) * spacing > section.crest_u + 1e-6 * spacing]
                            reach = [_corner(section, i) for i in behind]
                            assert reach[-1][0] > 0.0 and math.hypot(*reach[-1]) >= bench - 1e-6, case
                            assert all(x <= 0.0 or math.hypot(x, z) < bench for x, z in reach[:-1]), case
    assert stopped > 500, stopped


def _section(slope, dip, spacing, generation, linear):
    section = toppling_section(slope, slope_geometry(slope), 1, dip, spacing, generation, linear)
    return section if isinstance(section, TopplingSection) else None


def test_the_factor_of_safety_does_not_jump_as_the_face_gets_steeper():
    """RF-3: the bench design keeps the bench and sweeps the face up to 90°; its toppling curve fell to nothing there.
    Degree by degree, the factor never goes up with the face."""

    values = [_toppling(_steeper(float(face)))["fs"] for face in range(65, 91)]
    assert all(b <= a * (1.0 + 5e-3) for a, b in zip(values, values[1:])), values
    assert values[-1] < 0.61


def test_a_result_of_the_version_before_is_out_of_date():
    """RF-4: the stored result of a toppling computed with the rule before carries the version that computed it (0.1.0,
    the one of every version of development until this one), so opening its file does not take it as current."""

    project = default_project("metric_kpa").with_section("slope", _steeper(85.0))
    project = project.with_section("joints", TUTORIAL_4_JOINTS)
    result = compute(project)["toppling"]
    assert result.is_current(project) and not replace(result, program="0.1.0").is_current(project)
