"""Shared paths and settings."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
MODULE = 'JWL_Encounters_Compat'
SOURCE = ROOT / MODULE
JWL_PUBLIC = ROOT / 'examples' / 'JWL Soul Smithing' / 'Public' / 'JWL_SoulSmithing'


def setting(name: str) -> Path:
    text = (ROOT / 'build.yaml').read_text(encoding='utf-8')
    match = re.search(rf"^{name}:\s*'?(.+?)'?\s*$", text, re.M)
    if not match:
        raise SystemExit(f'ERROR: build.yaml does not set {name}')
    path = Path(match[1])
    path = path if path.is_absolute() else ROOT / path
    if not path.exists():
        raise SystemExit(f'ERROR: {name} not found: {path}')
    return path
