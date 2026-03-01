"""
Core Module - Traffic Sign Detection
Contains detector, camera, history, and config components
"""

from core.config import (
    # Paths
    APP_ROOT,
    PROJECT_ROOT,
    CAPTURES_DIR,
    HISTORY_FILE,
    DEMO_IMAGES_DIR,
    
    # Model
    get_model_path,
    DEFAULT_MODEL_PATH,
    
    # Detection
    DEFAULT_CONFIDENCE,
    DEFAULT_IOU_THRESHOLD,
    INFERENCE_IMAGE_SIZE,
    
    # Camera
    DEFAULT_CAMERA_INDEX,
    CAMERA_RESOLUTION,
    TARGET_FPS,
    AUTO_CAPTURE_COOLDOWN,
    
    # UI
    WINDOW_MIN_SIZE,
    WINDOW_DEFAULT_SIZE,
    HISTORY_PAGE_SIZE,
)

from core.detector import YOLODetector
from core.history import HistoryManager
from core.camera import CameraThread

__all__ = [
    # Classes
    'YOLODetector',
    'HistoryManager', 
    'CameraThread',
    
    # Config
    'get_model_path',
    'DEFAULT_CONFIDENCE',
    'CAPTURES_DIR',
    'HISTORY_FILE',
]
