"""Shared portable paths for all scripts. No hard-coded drive letters."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("MWI_HOME") or HERE
TMP = os.environ.get("MWI_TMP") or os.path.join(ROOT, "tmp")
PY = os.environ.get("MWI_PY") or sys.executable
PROFILES = os.environ.get("MWI_PROFILES") or os.path.join(ROOT, "profiles")
EXTENSIONS = os.path.join(ROOT, "extensions")

os.makedirs(TMP, exist_ok=True)
