"""Settings for the tests of this study."""

from __future__ import annotations

import os

# Many tests solve small systems of equations again and again. With several threads OpenBLAS then waits more than it counts, and the checks of a pull request
# would take many times as long. numpy reads this setting when it is loaded, and pytest loads this file before any test module of the study.
for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(name, "1")
