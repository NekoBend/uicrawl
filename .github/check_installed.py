"""Check that an installed uicrawl holds every file of the source, and no more.

python -I check_installed.py SRC, with the Python of the environment.
"""

import importlib.metadata
import sys
from pathlib import Path

src = Path(sys.argv[1])
wanted = {
    path.relative_to(src).as_posix()
    for path in (src / "uicrawl").rglob("*")
    if path.is_file() and "__pycache__" not in path.parts
}
files = importlib.metadata.distribution("uicrawl").files or []
found = {path.as_posix() for path in files if path.parts[0] == "uicrawl"}
found = {name for name in found if "__pycache__" not in name}
if "uicrawl/py.typed" not in wanted:
    sys.exit("src/uicrawl/py.typed is missing")
if found != wanted:
    sys.exit(f"missing: {sorted(wanted - found)}; not in src: {sorted(found - wanted)}")
