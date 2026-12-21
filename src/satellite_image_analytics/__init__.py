"""Satellite Image Analytics — stdlib-only multispectral analysis platform."""
from .api import SatelliteAnalyticsAPI
from .catalog import Catalog
from .config import AnalyticsConfig
from .models import BoundingBox, Scene, make_sample_scene
from .pipeline import AnalysisPipeline

__version__ = "1.0.0"
__all__ = [
    "SatelliteAnalyticsAPI", "Catalog", "AnalyticsConfig",
    "BoundingBox", "Scene", "make_sample_scene", "AnalysisPipeline",
    "__version__",
]
