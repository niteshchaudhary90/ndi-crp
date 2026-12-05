"""Central configuration constants for the NDI-CRP data and ML pipelines."""

from dataclasses import dataclass
from pathlib import Path
import os


PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = PROJECT_ROOT / "data"
RAW_DATA_DIR: Path = DATA_DIR / "raw"
PROCESSED_DATA_DIR: Path = DATA_DIR / "processed"
SAMPLE_DATA_DIR: Path = DATA_DIR / "sample"
DATA_REPORTS_DIR: Path = DATA_DIR / "reports"
ML_ARTIFACTS_DIR: Path = PROJECT_ROOT / "ml" / "artifacts"
FIGURES_DIR: Path = PROJECT_ROOT / "reports" / "figures"

BIPAD_API_BASE_URL: str = os.getenv(
    "BIPAD_API_BASE_URL",
    "https://bipadportal.gov.np/api/v1",
)
REQUEST_TIMEOUT_SECONDS: int = int(os.getenv("INGESTION_TIMEOUT_SECONDS", "30"))
RANDOM_SEED: int = 42
MODEL_VERSION: str = os.getenv("ACTIVE_MODEL_VERSION", "v1.0.0")

# Verified BIPAD hazard IDs from https://bipadportal.gov.np/api/v1/hazard/
TARGET_HAZARD_IDS: dict[int, str] = {
    11: "Flood",
    17: "Landslide",
    14: "Heavy Rainfall",
}

# Approximate geographic bounding box for Nepal (WGS84 decimal degrees)
NEPAL_BOUNDS: dict[str, float] = {
    "lat_min": 26.30,
    "lat_max": 30.50,
    "lon_min": 80.00,
    "lon_max": 88.25,
}


@dataclass(frozen=True)
class PipelinePaths:
    """Typed bundle of directories used across ingestion, EDA, and training."""

    raw_dir: Path = RAW_DATA_DIR
    processed_dir: Path = PROCESSED_DATA_DIR
    reports_dir: Path = DATA_REPORTS_DIR
    artifacts_dir: Path = ML_ARTIFACTS_DIR
    figures_dir: Path = FIGURES_DIR


def ensure_directories() -> PipelinePaths:
    """Create pipeline directories if missing and return their resolved paths."""
    paths = PipelinePaths()
    for folder in (
        paths.raw_dir,
        paths.processed_dir,
        paths.reports_dir,
        paths.artifacts_dir,
        paths.figures_dir,
    ):
        folder.mkdir(parents=True, exist_ok=True)
    return paths
