"""
Configuration Module for Traffic Sign Detection Local App
Centralizes all application settings and paths
"""

import os
from pathlib import Path

# =================================================================
# BASE PATHS
# =================================================================

# Get the directory containing this config file (local_app/core/)
CORE_DIR = Path(__file__).parent.resolve()

# Local app root directory (local_app/)
APP_ROOT = CORE_DIR.parent

# Project root directory (TrafficSignProject/)
PROJECT_ROOT = APP_ROOT.parent


# =================================================================
# MODEL CONFIG
# =================================================================

# Default model path - Detection model cho biển xa/nhỏ
DEFAULT_MODEL_PATH = CORE_DIR / "bestDetectTrafficSign.pt"

# Alternative model paths (fallback options)
# Ưu tiên: 1. Detection model, 2. GTSRB classification, 3. Generic YOLO
FALLBACK_MODEL_PATHS = [
    PROJECT_ROOT / "runs" / "detect" / "train" / "weights" / "best.pt",  # GTSRB 43 classes
    PROJECT_ROOT / "yolov8n.pt",
    PROJECT_ROOT / "yolo11n.pt",
]

def get_model_path():
    """
    Get the best available model path.
    Checks default path first, then fallbacks.
    
    Returns:
        str: Path to model file
    """
    if DEFAULT_MODEL_PATH.exists():
        return str(DEFAULT_MODEL_PATH)
    
    for path in FALLBACK_MODEL_PATHS:
        if path.exists():
            return str(path)
    
    # Return default even if not exists (let detector handle error)
    return str(DEFAULT_MODEL_PATH)


# =================================================================
# STORAGE CONFIG
# =================================================================

# Captures directory
CAPTURES_DIR = APP_ROOT / "captures"

# History file
HISTORY_FILE = APP_ROOT / "history.json"

# Thumbnails subdirectory
THUMBNAILS_DIR = CAPTURES_DIR / "thumbnails"

# Demo images directory
DEMO_IMAGES_DIR = APP_ROOT / "demo_images"

# Processed output directories
PROCESSED_IMAGES_DIR = APP_ROOT / "processed_images"
PROCESSED_VIDEOS_DIR = APP_ROOT / "processed_videos"


# =================================================================
# DETECTION CONFIG
# =================================================================

# Default confidence threshold
DEFAULT_CONFIDENCE = 0.55

# Default confidence range (min, max, step)
CONFIDENCE_RANGE = (0.1, 0.95, 0.05)

# Default IOU threshold for NMS
DEFAULT_IOU_THRESHOLD = 0.45

# Input image size for YOLO
INFERENCE_IMAGE_SIZE = 640

# Video processing limits (to prevent memory issues with 4K videos)
MAX_VIDEO_WIDTH = 1920  # Full HD max
MAX_VIDEO_HEIGHT = 1080
VIDEO_RESIZE_ENABLED = True  # Auto resize large videos


# =================================================================
# KEYBOARD SHORTCUTS
# =================================================================

SHORTCUTS = {
    'capture': 'F5',           # Chụp ảnh
    'stop_camera': 'Escape',   # Dừng camera
    'save': 'Ctrl+S',          # Lưu kết quả
    'export': 'Ctrl+E',        # Xuất file
    'fullscreen': 'F11',       # Toàn màn hình
    'zoom_in': 'Ctrl++',       # Phóng to
    'zoom_out': 'Ctrl+-',      # Thu nhỏ
}


# =================================================================
# CAMERA CONFIG
# =================================================================

# Default camera index
DEFAULT_CAMERA_INDEX = 0

# Camera resolution (width, height)
CAMERA_RESOLUTION = (1280, 720)

# Target FPS
TARGET_FPS = 30

# Auto-capture settings
AUTO_CAPTURE_COOLDOWN = 3.0  # seconds between captures
AUTO_CAPTURE_MIN_CONFIDENCE = 0.6

# Duplicate detection settings
DUPLICATE_HASH_THRESHOLD = 0.9  # 90% similarity = duplicate


# =================================================================
# UI CONFIG
# =================================================================

# Main window size
WINDOW_MIN_SIZE = (1200, 800)
WINDOW_DEFAULT_SIZE = (1400, 900)

# History grid settings
HISTORY_PAGE_SIZE = 20
HISTORY_THUMBNAIL_SIZE = (200, 200)

# Pagination
BATCH_LOAD_SIZE = 50


# =================================================================
# EXPORT CONFIG
# =================================================================

# Export formats supported
EXPORT_FORMATS = ['csv', 'json']

# Default export directory
EXPORT_DIR = APP_ROOT / "test_result"


# =================================================================
# LOGGING CONFIG
# =================================================================

# Log level: DEBUG, INFO, WARNING, ERROR
LOG_LEVEL = "INFO"

# Log format
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"


# =================================================================
# SPEED SIGN VERIFICATION
# =================================================================

# Valid speed limits (km/h)
VALID_SPEED_LIMITS = [20, 30, 50, 60, 70, 80, 100, 120]

# OCR tolerance for speed matching
OCR_SPEED_TOLERANCE = 10  # km/h


# =================================================================
# INITIALIZATION
# =================================================================

def ensure_directories():
    """Create necessary directories if they don't exist."""
    dirs_to_create = [
        CAPTURES_DIR,
        THUMBNAILS_DIR,
        PROCESSED_IMAGES_DIR,
        PROCESSED_VIDEOS_DIR,
        EXPORT_DIR,
    ]
    
    for dir_path in dirs_to_create:
        dir_path.mkdir(parents=True, exist_ok=True)


# Auto-create directories on import
ensure_directories()


# =================================================================
# HELPER FUNCTIONS
# =================================================================

def get_capture_path(source: str, extension: str = "jpg") -> Path:
    """
    Generate a unique capture file path.
    
    Args:
        source: 'camera', 'upload', 'snapshot'
        extension: File extension
        
    Returns:
        Path object for the new capture
    """
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{source}_{timestamp}.{extension}"
    return CAPTURES_DIR / filename


def get_export_path(export_type: str = "csv") -> Path:
    """
    Generate a unique export file path.
    
    Args:
        export_type: 'csv' or 'json'
        
    Returns:
        Path object for the export file
    """
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"history_export_{timestamp}.{export_type}"
    return EXPORT_DIR / filename
