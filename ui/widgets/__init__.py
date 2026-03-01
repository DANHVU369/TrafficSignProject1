"""
Widgets Package
Export all custom widgets
"""

# Metric cards
from .metric_card import (
    MetricCard,
    FPSCard,
    InferenceCard,
    DetectionCard,
    CaptureCard,
    ConfidenceCard,
    MetricRow  # ← CẦN CÓ DÒNG NÀY!
)

# Detection boxes
from .detection_box import (
    DetectionBox,
    WarningBox,
    DetectionList
)

# Image viewers
from .image_viewer import (
    ImageViewerDialog,
    SimpleImageViewer,
    ZoomableLabel
)

# History cards (NEW - nếu đã tạo)
try:
    from .history_card import (
        HistoryCard,
        EmptyHistoryWidget,
        LoadingHistoryWidget
    )
    _HAS_HISTORY_CARD = True
except ImportError:
    _HAS_HISTORY_CARD = False

# Session stat cards (NEW - nếu đã tạo)
try:
    from .session_stat_card import (
        SessionStatCard,
        SessionStatsRow,
        FilterPanel
    )
    _HAS_SESSION_STAT = True
except ImportError:
    _HAS_SESSION_STAT = False

# Define __all__ for explicit exports
__all__ = [
    # Metric cards
    'MetricCard',
    'FPSCard',
    'InferenceCard',
    'DetectionCard',
    'CaptureCard',
    'ConfidenceCard',
    'MetricRow',  # ← CẦN CÓ DÒNG NÀY!
    
    # Detection boxes
    'DetectionBox',
    'WarningBox',
    'DetectionList',
    
    # Image viewers
    'ImageViewerDialog',
    'SimpleImageViewer',
    'ZoomableLabel',
]

# Add history widgets if available
if _HAS_HISTORY_CARD:
    __all__.extend([
        'HistoryCard',
        'EmptyHistoryWidget',
        'LoadingHistoryWidget',
    ])

if _HAS_SESSION_STAT:
    __all__.extend([
        'SessionStatCard',
        'SessionStatsRow',
        'FilterPanel',
    ])