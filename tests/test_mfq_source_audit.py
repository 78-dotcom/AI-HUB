import importlib.util
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum" / "source_audit.py"
SPEC = importlib.util.spec_from_file_location("mfq_source_audit", MODULE)
source_audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(source_audit)

undefined