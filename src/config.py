from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATA_RAW = ROOT / "data" / "raw"
DATA_EXTERNAL = ROOT / "data" / "external"
DATA_CLEAN = ROOT / "data" / "clean"
MODELS = ROOT / "models"
FIGURES = ROOT / "deck" / "figures"

RANDOM_STATE = 42