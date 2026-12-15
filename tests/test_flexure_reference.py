# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R01-01: the block flexure toppling against the program of reference and against the finite elements.

The numbers are external (rule 1): the batch results of the program of reference (15 digits), whose name is not
written (rule 9), for the 22 problems of its verification manual of block flexure toppling; its tables block by block
of problems 1a, 2b, 2e and 3a (kN for its 100 m of slope, two decimals); the factors of safety by finite elements
that manual publishes; and the published results of its tutorial on block flexure toppling, which were not used to
find the rules of R01-01.
"""

from __future__ import annotations

import math
from contextlib import contextmanager

from ogr_suprablock.core.loads.model import Application, FacePressure, Loads, PointLoad, Seismic
from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.support.model import TREND_PLUNGE, SpotBolt, Support
from ogr_suprablock.core.toppling import analysis
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results

from test_support_forces import simple
from test_toppling_analysis import prop, toppling_joints

#: the ratios of the point of application of problems 2, 6 and 7
RATIOS_59 = Application(0.59, 0.59, 0.9)

#: name → (face dip, face dip direction, height, overall base, joint dip, spacing, unit weight, rock (c, φ, σt), joint
#: property, base property, the factor of safety of the program of reference); a property is (c, φ, σt) of
#: Mohr-Coulomb or ("bb", JRC, JCS, φr) of Barton-Bandis; every slope 100 m long, its upper face horizontal
PROBLEMS = {
    "1a": (57.0, 180.0, 93.0, 30.0, 60.0, 10.0, 27.0, (1000.0, 50.0, 50.0), (100.0, 38.0, 100.0), None,
           2.01233537630202),
    "1b": (57.0, 180.0, 93.0, 30.0, 60.0, 10.0, 27.0, (1000.0, 40.0, 100.0), (50.0, 26.0, 50.0), None,
           1.26904858822921),
    "1c": (57.0, 180.0, 93.0, 30.0, 60.0, 10.0, 32.0, (4000.0, 60.0, 100.0), (200.0, 45.0, 50.0), None,
           2.78183247630056),
    "1d": (57.0, 180.0, 93.0, 30.0, 60.0, 10.0, 19.0, (2540.0, 56.0, 82.0), (160.0, 44.0, 46.0), None,
           3.01351104081613),
    "2a": (78.0, 180.0, 85.0, 51.0, 39.0, 7.6, 27.0, (1000.0, 40.0, 100.0), (100.0, 38.0, 100.0), None,
           1.60719556630592),
    "2b": (78.0, 180.0, 85.0, 51.0, 39.0, 7.6, 27.0, (1200.0, 54.0, 85.0), (50.0, 25.0, 50.0), None,
           0.956096454378849),
    "2c": (78.0, 180.0, 85.0, 51.0, 39.0, 7.6, 33.0, (4000.0, 60.0, 100.0), (250.0, 45.0, 150.0), None,
           2.26431351085988),
    "2d": (78.0, 180.0, 85.0, 51.0, 39.0, 7.6, 23.0, (800.0, 43.0, 52.0), (60.0, 30.0, 40.0), None,
           1.16253239281753),
    "2e": (78.0, 180.0, 85.0, 51.0, 39.0, 7.6, 23.0, (800.0, 43.0, 52.0), (100.0, 50.0, 100.0), (60.0, 30.0, 40.0),
           1.7568599336765),
    "3a": (41.0, 180.0, 93.0, 30.0, 60.0, 13.0, 40.0, (400.0, 34.0, 50.0), (50.0, 30.0, 50.0), None,
           1.822999742318),
    "3b": (41.0, 180.0, 93.0, 30.0, 60.0, 13.0, 40.0, (300.0, 30.0, 60.0), (45.0, 25.0, 40.0), None,
           1.47351061351313),
    "3c": (41.0, 180.0, 93.0, 30.0, 60.0, 13.0, 35.0, (600.0, 60.0, 130.0), (85.0, 36.0, 80.0), None,
           3.44613021819947),
    "4a BB": (57.0, 180.0, 93.0, 30.0, 60.0, 10.0, 32.0, (800.0, 45.0, 50.0), ("bb", 10.0, 10000.0, 30.0), None,
              1.5950966834018),
    "4a MC": (57.0, 180.0, 93.0, 30.0, 60.0, 10.0, 32.0, (800.0, 45.0, 50.0), (79.5, 36.6, 0.0), None,
              1.67230480147501),
    "4b BB": (57.0, 180.0, 93.0, 30.0, 60.0, 10.0, 19.0, (800.0, 45.0, 50.0), ("bb", 8.0, 7000.0, 20.0), None,
              1.09758793103627),
    "4b MC": (57.0, 180.0, 93.0, 30.0, 60.0, 10.0, 19.0, (800.0, 45.0, 50.0), (39.5, 24.7, 0.0), None,
              1.21390538638621),
    "4c BB": (57.0, 180.0, 93.0, 30.0, 60.0, 10.0, 32.0, (800.0, 45.0, 50.0), ("bb", 5.0, 500.0, 15.0), None,
              0.522094461878439),
    "4c MC": (57.0, 180.0, 93.0, 30.0, 60.0, 10.0, 32.0, (800.0, 45.0, 50.0), (17.2, 12.6, 0.0), None,
              0.509162814827451),
    # problems 5 to 7 face north, with bolts (5a), point loads (5b), a pressure on the face (6) and seismic (7)
    "5a": (57.0, 0.0, 93.0, 30.0, 60.0, 10.0, 27.0, (1000.0, 50.0, 50.0), (100.0, 38.0, 100.0), None,
           2.16076317173031),
    "5b": (57.0, 0.0, 93.0, 30.0, 60.0, 10.0, 27.0, (1000.0, 40.0, 100.0), (50.0, 26.0, 50.0), None,
           1.40031078388238),
    "6": (78.0, 0.0, 85.0, 51.0, 39.0, 7.6, 27.0, (1200.0, 54.0, 85.0), (50.0, 25.0, 50.0), None,
          1.54792848217077),
    "7": (78.0, 180.0, 85.0, 51.0, 39.0, 7.6, 33.0, (4000.0, 60.0, 100.0), (250.0, 45.0, 150.0), None,
          2.97161128660704),
}
#: the factors of safety by finite elements the verification manual publishes
FINITE_ELEMENTS = {"1a": 2.00, "1b": 1.25, "1c": 2.85, "1d": 3.05, "2a": 1.61, "2b": 1.01, "2c": 2.34, "2d": 1.22,
                   "2e": 1.89, "3a": 1.87, "3b": 1.50, "3c": 3.60, "4a BB": 1.75, "4b BB": 1.25, "4c BB": 0.55}
#: the tables of the program of reference, from the toe: the two forces a block needs from the one below (to topple
#: and to slide, or to bend and to shear through the rock) and the shear of the joint above it, kN for 100 m
TABLES = {
    "1a": ((-306992.51, -0.01, 32475.08), (51037.01, -155577.05, 222763.91), (377842.37, 475942.3, 249546.74),
           (479709.8, -97995.54, 319342.33), (548123.18, 594264.05, 325525.81), (544974.37, -103418.91, 384155.42),
           (606696.85, 630768.72, 369739.54), (528421.86, -199383.38, 403320.16), (540582.55, 549698.24, 368304.93),
           (394294.21, -372310.85, 373102.09), (264062.85, 362419.08, 267504.32), (164331.35, -483866.65, 241044.7),
           (90420.14, 170077.51, 158788.35), (32109.6, -516891.32, 147855.68), (-8786.6, 77848.1, 88940.73),
           (-78145.99, -538841.38, 60250.17), (-88596.83, -8336.04, 31559.61), (-151525.67, -500842.95, 2869.06),
           (-690366.58, -47140.63, 0.0)),
    "2b": ((-154294.78, 0.01, 26765.01), (34116.85, -850879.89, 295749.66), (464589.91, 544109.12, 287978.87),
           (486654.38, -854731.14, 458927.15), (705305.43, 795637.23, 403334.73), (640131.13, -894585.14, 563158.21),
           (805684.45, 926304.21, 459744.15), (672746.76, -988525.28, 578835.34), (720254.97, 875404.16, 427599.64),
           (523795.35, -1147039.31, 484113.97), (300364.58, 601002.21, 219639.66), (159369.19, -1098478.8, 192322.97),
           (68312.42, 203993.59, 43750.23), (-48722.8, -975991.92, 0.0)),
    "2e": ((-133668.41, 0.0, 19989.63), (-594055.63, 13221.7, 373578.59), (160242.03, 501982.43, 340349.73),
           (367679.81, 420503.85, 630351.35), (384155.07, 815525.35, 529721.69), (549357.24, 634685.83, 756135.96),
           (466767.39, 935968.1, 588105.5), (587596.85, 655767.62, 750932.42), (429976.27, 863310.66, 515501.15),
           (458080.19, 483749.23, 612373.08), (245107.47, 596296.32, 248448.2), (138556.69, -50693.79, 248189.22),
           (54042.11, 216926.23, 47618.42), (-26118.2, -281273.16, 0.0)),
    "3a": ((-589911.76, -0.11, 11182.33), (-3578943.14, 24366.52, 108664.48), (-328031.2, 310285.2, 102816.75),
           (-213603.86, 269936.86, 183369.32), (18476.44, 502399.88, 156639.81), (55174.68, 396116.72, 220262.79),
           (136715.05, 575124.09, 172651.49), (142798.92, 402906.1, 219344.88), (142164.51, 528457.82, 150851.8),
           (116069.86, 290305.01, 180615.6), (40499.13, 362401.08, 74597.06), (-118838.2, 53042.33, 83016.0),
           (-153027.31, 144625.35, 16626.93), (-402017.24, -228637.31, 0.0)),
}


def _property(key: str, data: tuple):
    if data[0] == "bb":
        return prop(key, model="barton_bandis", barton_bandis=data[1:])
    return prop(key, *data)


def _problem(name: str) -> tuple[Slope, object, TopplingOptions]:
    dip, direction, height, base, joint_dip, spacing, unit_weight, rock, joint, bed, _ = PROBLEMS[name]
    c, phi, sigma = rock
    slope = Slope(face=SlopeFace(dip, direction, height, False, False, 100.0),
                  upper_face=UpperFace(0.0, direction, True, 10.0), base=Base(base),
                  material=Material(unit_weight, phi, c, sigma))
    joints = toppling_joints(((joint_dip, (direction + 180.0) % 360.0),), spacing, _property("j", joint),
                             _property("b", bed) if bed is not None else None)
    loads, support = None, None
    if name[0] in "267":
        loads = Loads(application=RATIOS_59)
    if name == "5a":  # three bolts of 60 MN, horizontal, at 91, 82 and 72 m below the crest
        down = math.sin(math.radians(dip))
        support = Support(tuple(simple(60000.0, key=k) for k in ("b1", "b2", "b3")),
                          spot_bolts=tuple(SpotBolt(k, length, TREND_PLUNGE, 180.0, 0.0, horizontal=0.0,
                                                    vertical=depth / down)
                                           for k, length, depth in (("b1", 50.0, 91.0), ("b2", 50.0, 82.0),
                                                                    ("b3", 60.0, 72.0))))
    if name == "5b":  # four point loads of 60 MN, horizontal
        loads = Loads(point_loads=tuple(PointLoad(180.0, 0.0, 60000.0, height_below_crest=h, distance_from_crest=d)
                                        for h, d in ((90.5, 91.0), (81.0, 81.0), (71.5, 72.0), (62.0, 62.0))))
    if name == "6":  # 300 kPa on the face, 180/39
        loads = Loads(slope_face=FacePressure(True, 180.0, 39.0, 300.0), application=RATIOS_59)
    if name == "7":  # seismic, k_h −0.3 and k_v 0.15
        loads = Loads(seismic=Seismic(horizontal=-0.3, vertical=0.15), application=RATIOS_59)
    return slope, joints, TopplingOptions(model="block_flexure", loads=loads, support=support)


def _fs(name: str) -> float:
    return toppling_results(*_problem(name))["min_fs"]


@contextmanager
def _at(factor: float):
    """The limit state at ``factor``: the search of the factor of safety gives it (restored after)."""

    found = analysis._Blocks.group_fs
    analysis._Blocks.group_fs = lambda self, lo, hi: factor
    try:
        yield
    finally:
        analysis._Blocks.group_fs = found


# ------------------------------------------------------------ the factors of safety


def test_the_22_problems_give_the_factor_of_safety_of_the_program_of_reference():
    """R01-01, «Validación»: the 21 problems without a pressure on the face at 1e-7 (the resolution of its search); problem 6, with one, at 3 % (its
    distribution on the toppling blocks differs, out of R01-01 as in R01-02)."""

    for name, problem in PROBLEMS.items():
        expected = problem[-1]
        tolerance = 0.03 if name == "6" else 1e-7
        got = _fs(name)
        assert abs(got / expected - 1.0) <= tolerance, (name, got, expected)


def test_the_tables_block_by_block_are_those_of_the_program_of_reference():
    """R01-01, «Validación»: at the factor of safety of the program of reference, the forces each block needs from
    the one below and the shear of the joint above it, to 0.1 kN for the 100 m of slope."""

    for name, table in TABLES.items():
        with _at(PROBLEMS[name][-1]):
            blocks = toppling_results(*_problem(name))["orientations"][0]["blocks"]
        assert len(blocks) == len(table), name
        for i, (block, (first, second, shear)) in enumerate(zip(blocks, table)):
            if block["column"] == "flexural":
                got = (block["flexural_force"], block["shearing_force"])
            else:
                got = (block["toppling_force"], block["sliding_force"])
            above = blocks[i + 1]["joint_shear"] if i + 1 < len(blocks) else 0.0
            for value, expected in zip((*got, above), (first, second, shear)):
                assert abs(100.0 * value - expected) <= 0.1, (name, i + 1, 100.0 * value, expected)


def test_a_failure_narrower_than_the_step_is_not_seen_and_a_wider_one_is():
    """R01-01, RF-5: in problem 1a the toe fails between F = 1.9633 and 1.9649 (a block above changes from sliding to
    toppling and pushes higher), narrower than the step of 0.01, and the factor of safety is 2.012; in problem 4a with
    Barton-Bandis it fails between 1.5951 and 1.613, and the factor of safety is 1.5951."""

    for name, inside, before in (("1a", 1.964, 1.962), ("4a BB", 1.60, 1.59)):
        for factor, fails in ((inside, True), (before, False)):
            with _at(factor):
                toe = toppling_results(*_problem(name))["orientations"][0]["blocks"][0]
            assert (max(toe["toppling_force"], toe["sliding_force"]) > 0.0) is fails, (name, factor)
    assert abs(_fs("1a") - 2.01233537630202) <= 1e-8 * 2.0
    assert abs(_fs("4a BB") - 1.5950966834018) <= 1e-8 * 2.0


# ------------------------------------------------------------ data not used to find the rules


def test_the_tutorial_on_block_flexure_toppling_gives_its_published_factors():
    """Slope 60°, 60 m, joints 60/000 every 8 m with c 20 kPa and φ 30° (also the base), γ 25 kN/m³, per metre: with the
    rock by default (φ 38°, no cohesion nor tension) 0.912, with φ 30° 0.845 (published, three decimals)."""

    joints = toppling_joints(((60.0, 0.0),), 8.0, prop("p1", 20.0, 30.0))
    for friction, published in ((38.0, 0.912), (30.0, 0.845)):
        slope = Slope(face=SlopeFace(60.0, 180.0, 60.0, False, True, 1.0), upper_face=UpperFace(0.0, 180.0, True, 7.5),
                      base=Base(30.0), material=Material(25.0, friction, 0.0, 0.0))
        got = toppling_results(slope, joints, TopplingOptions(model="block_flexure"))["min_fs"]
        assert abs(got - published) <= 0.0005, (friction, got)


def test_the_finite_elements_are_within_4_5_percent_on_average():
    """R01-01, RF-3: the calibrated moment comes within 4.1 % of the finite elements on average (absolute), the 15
    problems they are published for; none further than 12.5 %."""

    errors = [_fs(name) / published - 1.0 for name, published in FINITE_ELEMENTS.items()]
    assert sum(abs(e) for e in errors) / len(errors) < 0.045, errors
    assert max(abs(e) for e in errors) < 0.125, errors
