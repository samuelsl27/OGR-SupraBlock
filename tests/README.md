# Tests

The suite's runner is OGR-CoreBlock's (`ogr_coreblock.testing.runner`);
`tests/_runner.py` only says what this repository is (spec 001, RF-1). It runs
with the core of the pinned tag, installed; `--dev-core` tries a core tree
that has no tag yet, and is no evidence (commands in `AGENTS.md`).

Test files are `test_<area>.py` with argument-less `test_*` functions; no
pytest. A file names its timing tests in `TIMED`; they run at the end, on
their own.

Helpers beside the tests (not tests themselves):

| File | What it gives |
|---|---|
| `_shared.py` | The checks OGR-CoreBlock owns (rule 9), from `ogr_coreblock.testing` |
| `_fakes.py` | Analyses that exist only in the tests (spec 001 registers none) |
| `_gui.py` | A program with empty preferences, the questions of the window answered by the test |
| `data/format_v<N>.ogrsb` | The sample of each version of the project format: it must keep opening |
