"""
Camera Thread Module - Enhanced Version
Handles camera capture, detection, and smart auto-capture

NEW FEATURES:
- Smart duplicate detection prevention
- Enhanced auto-capture logic
- Better performance optimization
- Improved error handling
- Rich info overlay
"""

from PyQt5.QtCore import QThread, pyqtSignal
import cv2
import numpy as np
import time
from datetime import datetime
import os
import logging
from threading import Lock
from collections import defaultdict

# Import centralized config
from core.config import (
    CAPTURES_DIR,
    DEFAULT_CAMERA_INDEX,
    CAMERA_RESOLUTION,
    TARGET_FPS,
    DEFAULT_CONFIDENCE,
    DEFAULT_IOU_THRESHOLD,
    AUTO_CAPTURE_COOLDOWN,
    AUTO_CAPTURE_MIN_CONFIDENCE
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CameraThread(QThread):
    """
    Enhanced Camera Thread for detection and capture
    
    NEW FEATURES:
    - Class-based duplicate detection
    - Smart capture cooldown per class
    - Enhanced info overlay with class list
    - Performance optimization
    - Better error recovery
    
    IMPORTANT: All cv2 operations happen in this thread.
    Signals are used to communicate with main GUI thread.
    """
    
    # ========================================================================
    # SIGNALS - Thread-safe communication với GUI
    # ========================================================================
    
    # Frame update (RGB for Qt display)
    frame_ready = pyqtSignal(np.ndarray, float, float, int)
    # Args: frame_rgb, fps, inference_time, num_detections
    
    # Detection event
    detection_made = pyqtSignal(list, np.ndarray)
    # Args: detections_list, original_frame_bgr
    
    # Capture saved event
    capture_saved = pyqtSignal(str, list, object)
    # Args: filename, detections_list, annotated_frame_bgr (np.ndarray)
    
    # Error event
    error_occurred = pyqtSignal(str)
    # Args: error_message
    
    # NEW: Class detection event (for tracking unique classes)
    new_class_detected = pyqtSignal(str)
    # Args: class_name
    
    
    def __init__(self, detector, parent=None):
        """
        Initialize camera thread
        
        Args:
            detector: YOLODetector instance (must be thread-safe)
            parent: Parent widget (optional)
        """
        super().__init__(parent)
        
        self.detector = detector
        self.running = False
        self.max_read_failures = 10
        
        # ====================================================================
        # CAMERA SETTINGS - From config
        # ====================================================================
        self.camera_index = DEFAULT_CAMERA_INDEX
        self.frame_width = CAMERA_RESOLUTION[0]
        self.frame_height = CAMERA_RESOLUTION[1]
        self.target_fps = TARGET_FPS
        
        # ====================================================================
        # DETECTION SETTINGS - From config
        # ====================================================================
        self.confidence = DEFAULT_CONFIDENCE
        self.iou_threshold = DEFAULT_IOU_THRESHOLD
        
        # ====================================================================
        # DISPLAY SETTINGS
        # ====================================================================
        self.show_boxes = True
        self.show_labels = True
        self.show_conf = True
        
        # ====================================================================
        # AUTO-CAPTURE SETTINGS - From config
        # ====================================================================
        self.auto_capture_enabled = True
        self.capture_cooldown = AUTO_CAPTURE_COOLDOWN
        self.last_capture_time = 0
        self.capture_count = 0
        
        # NEW: Track detection state for smarter capture
        self.previous_had_detection = False
        self.previous_detections = []  # List of class names from previous frame
        self.detection_stable_frames = 0  # Counter for stable detection
        self.stability_threshold = 3  # Frames needed for stable detection
        
        # NEW: Per-class tracking for duplicate prevention
        self.detected_classes_current_session = set()  # Classes seen this session
        self.class_first_seen = {}  # {class_name: timestamp}
        
        # ====================================================================
        # MANUAL CAPTURE TRIGGER
        # ====================================================================
        self.manual_capture_triggered = False
        
        # ====================================================================
        # FPS CALCULATION - OPTIMIZED
        # ====================================================================
        self.fps = 0.0
        self.frame_count = 0
        self.fps_start_time = time.time()
        self.fps_update_interval = 1.0  # Update FPS every 1 second
        
        # ====================================================================
        # PERFORMANCE TRACKING
        # ====================================================================
        self.total_frames_processed = 0
        self.total_detections = 0
        self.session_start_time = None
        
        # ====================================================================
        # DIRECTORY SETUP - From config
        # ====================================================================
        self.captures_dir = str(CAPTURES_DIR)
        os.makedirs(self.captures_dir, exist_ok=True)
        
        # ====================================================================
        # THREAD LOCK - Thread-safe access to shared variables
        # ====================================================================
        self._lock = Lock()
        
        logger.info("CameraThread initialized with thread-safe config")
    
    
    def run(self):
        """
        Main thread loop - runs in separate thread
        
        This is the entry point when thread.start() is called.
        All cv2 operations happen here.
        """
        
        logger.info(f"Camera thread starting (index={self.camera_index})")
        self.session_start_time = time.time()
        
        # ====================================================================
        # OPEN CAMERA
        # ====================================================================
        cap = cv2.VideoCapture(self.camera_index)
        
        if not cap.isOpened():
            error_msg = f"Cannot open camera (index={self.camera_index})"
            logger.error(error_msg)
            self.error_occurred.emit(error_msg)
            return
        
        # ====================================================================
        # CONFIGURE CAMERA
        # ====================================================================
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.frame_width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.frame_height)
        cap.set(cv2.CAP_PROP_FPS, self.target_fps)
        
        # Verify settings
        actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        actual_fps = int(cap.get(cv2.CAP_PROP_FPS))
        
        logger.info(f"Camera opened: {actual_width}×{actual_height} @ {actual_fps}fps")
        
        # ====================================================================
        # MAIN LOOP
        # ====================================================================
        self.running = True
        loop_count = 0
        
        while self.running:
            loop_count += 1
            loop_start_time = time.time()
            
            # ================================================================
            # READ FRAME
            # ================================================================
            ret, frame = cap.read()
            
            if not ret:
                error_msg = "Failed to read frame from camera"
                logger.error(error_msg)
                self.error_occurred.emit(error_msg)
                break
            
            # frame is BGR format from cv2
            
            # ================================================================
            # RUN DETECTION
            # ================================================================
            try:
                # Dung detect (two-stage) de tranh nhan dien sai
                detections, annotated_bgr, inference_time = self.detector.detect(
                    frame,
                    conf_threshold=self.confidence,
                    iou_threshold=self.iou_threshold
                )
                
                self.total_frames_processed += 1
                self.total_detections += len(detections)
                
            except Exception as e:
                logger.error(f"Detection error: {e}", exc_info=True)
                detections = []
                annotated_bgr = frame.copy()
                inference_time = 0.0
            
            # annotated_bgr is BGR format with boxes/labels drawn
            
            # ================================================================
            # UPDATE FPS
            # ================================================================
            self.frame_count += 1
            elapsed = time.time() - self.fps_start_time
            
            if elapsed >= self.fps_update_interval:
                self.fps = self.frame_count / elapsed
                self.frame_count = 0
                self.fps_start_time = time.time()
            
            # ================================================================
            # PROCESS DETECTIONS - NEW ENHANCED LOGIC
            # ================================================================
            has_detection = len(detections) > 0
            current_classes = [det['class'] for det in detections]
            
            # Track new classes detected
            for class_name in current_classes:
                if class_name not in self.detected_classes_current_session:
                    self.detected_classes_current_session.add(class_name)
                    self.class_first_seen[class_name] = time.time()
                    self.new_class_detected.emit(class_name)
                    logger.info(f"New class detected: {class_name}")
            
            # ================================================================
            # SMART AUTO-CAPTURE LOGIC - ENHANCED
            # ================================================================
            should_capture = False
            capture_reason = ""
            
            if has_detection:
                current_time = time.time()
                time_since_last = current_time - self.last_capture_time
                
                if self.auto_capture_enabled:
                    # Condition 1: First detection after no detection
                    if not self.previous_had_detection:
                        if time_since_last > self.capture_cooldown:
                            should_capture = True
                            capture_reason = "first_detection"
                            logger.debug("Auto-capture: first detection")
                    
                    # Condition 2: New classes appeared
                    elif set(current_classes) != set(self.previous_detections):
                        if time_since_last > self.capture_cooldown:
                            new_classes = set(current_classes) - set(self.previous_detections)
                            if new_classes:
                                should_capture = True
                                capture_reason = f"new_classes: {new_classes}"
                                logger.debug(f"Auto-capture: new classes {new_classes}")
                    
                    # Condition 3: Number of detections changed significantly
                    elif abs(len(current_classes) - len(self.previous_detections)) >= 2:
                        if time_since_last > self.capture_cooldown:
                            should_capture = True
                            capture_reason = f"count_change: {len(self.previous_detections)} → {len(current_classes)}"
                            logger.debug(f"Auto-capture: significant count change")
                
                # Update detection stability
                if current_classes == self.previous_detections:
                    self.detection_stable_frames += 1
                else:
                    self.detection_stable_frames = 0
            
            # ================================================================
            # MANUAL CAPTURE TRIGGER
            # ================================================================
            if self.manual_capture_triggered:
                should_capture = True
                capture_reason = "manual"
                self.manual_capture_triggered = False
                logger.debug("Manual capture triggered")
            
            # ================================================================
            # DRAW ENHANCED INFO OVERLAY
            # ================================================================
            display_frame = self._draw_enhanced_overlay(
                annotated_bgr.copy(),
                detections,
                inference_time
            )
            
            # ================================================================
            # EXECUTE CAPTURE
            # ================================================================
            if should_capture:
                self._save_capture(
                    annotated_bgr,  # BGR format
                    detections,
                    capture_reason
                )
                self.last_capture_time = time.time()
                self.capture_count += 1
            
            # ================================================================
            # UPDATE STATE
            # ================================================================
            self.previous_had_detection = has_detection
            self.previous_detections = current_classes.copy()
            
            # ================================================================
            # CONVERT BGR → RGB FOR QT DISPLAY
            # ================================================================
            frame_rgb = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
            
            # ================================================================
            # EMIT SIGNALS TO GUI THREAD
            # ================================================================
            self.frame_ready.emit(
                frame_rgb,
                self.fps,
                inference_time,
                len(detections)
            )
            
            if has_detection:
                self.detection_made.emit(detections, frame)
            
            # ================================================================
            # FRAME RATE CONTROL - ADAPTIVE
            # ================================================================
            loop_time = time.time() - loop_start_time
            target_loop_time = 1.0 / self.target_fps
            
            if loop_time < target_loop_time:
                time.sleep(target_loop_time - loop_time)
        
        # ====================================================================
        # CLEANUP & STATISTICS
        # ====================================================================
        cap.release()
        
        session_duration = time.time() - self.session_start_time
        avg_fps = self.total_frames_processed / session_duration if session_duration > 0 else 0
        
        logger.info(
            f"Camera thread stopped\n"
            f"  Frames processed: {self.total_frames_processed}\n"
            f"  Total detections: {self.total_detections}\n"
            f"  Captures: {self.capture_count}\n"
            f"  Unique classes: {len(self.detected_classes_current_session)}\n"
            f"  Duration: {session_duration:.1f}s\n"
            f"  Avg FPS: {avg_fps:.1f}"
        )
    
    
    def _draw_enhanced_overlay(self, frame, detections, inference_time):
        """
        Draw enhanced info overlay on frame
        
        Args:
            frame: BGR frame (will be modified)
            detections: List of detection dicts
            inference_time: Inference time in ms
            
        Returns:
            Modified frame
        """
        h, w = frame.shape[:2]
        
        # ================================================================
        # TOP LEFT: Performance metrics
        # ================================================================
        y_offset = 25
        line_height = 30
        
        # FPS with color coding
        fps_color = (0, 255, 0) if self.fps >= 20 else (0, 165, 255) if self.fps >= 10 else (0, 0, 255)
        cv2.putText(
            frame,
            f"FPS: {self.fps:.1f}",
            (10, y_offset),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            fps_color,
            2
        )
        y_offset += line_height
        
        # Inference time
        inf_color = (0, 255, 0) if inference_time < 50 else (0, 165, 255) if inference_time < 100 else (0, 0, 255)
        cv2.putText(
            frame,
            f"Inference: {inference_time:.1f}ms",
            (10, y_offset),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            inf_color,
            2
        )
        y_offset += line_height
        
        # ================================================================
        # MIDDLE LEFT: Detection info
        # ================================================================
        if len(detections) > 0:
            # Detection count
            cv2.putText(
                frame,
                f"Detections: {len(detections)}",
                (10, y_offset),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2
            )
            y_offset += line_height
            
            # Class list (up to 5)
            class_count = defaultdict(int)
            for det in detections:
                class_count[det['class']] += 1
            
            for i, (cls, count) in enumerate(list(class_count.items())[:5]):
                text = f"  {cls}" if count == 1 else f"  {cls} x{count}"
                cv2.putText(
                    frame,
                    text,
                    (10, y_offset),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (255, 255, 255),
                    1
                )
                y_offset += 20
            
            if len(class_count) > 5:
                cv2.putText(
                    frame,
                    f"  ... +{len(class_count) - 5} more",
                    (10, y_offset),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (180, 180, 180),
                    1
                )
        
        # ================================================================
        # TOP RIGHT: Session statistics
        # ================================================================
        # Capture count
        text = f"Captures: {self.capture_count}"
        text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
        cv2.putText(
            frame,
            text,
            (w - text_size[0] - 10, 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 0),
            2
        )
        
        # Unique classes
        text = f"Unique: {len(self.detected_classes_current_session)}"
        text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
        cv2.putText(
            frame,
            text,
            (w - text_size[0] - 10, 55),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 165, 0),
            2
        )
        
        # ================================================================
        # BOTTOM: Status bar
        # ================================================================
        status_bg_height = 40
        # Semi-transparent background
        overlay = frame.copy()
        cv2.rectangle(
            overlay,
            (0, h - status_bg_height),
            (w, h),
            (0, 0, 0),
            -1
        )
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
        
        # Status text
        if self.auto_capture_enabled:
            status = "AUTO-CAPTURE: ON"
            status_color = (0, 255, 0)
        else:
            status = "AUTO-CAPTURE: OFF"
            status_color = (128, 128, 128)
        
        cv2.putText(
            frame,
            status,
            (10, h - 12),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            status_color,
            2
        )
        
        # Confidence threshold
        conf_text = f"Conf: {self.confidence:.2f}"
        cv2.putText(
            frame,
            conf_text,
            (250, h - 12),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )
        
        # Timestamp
        timestamp = datetime.now().strftime('%H:%M:%S')
        time_size = cv2.getTextSize(timestamp, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
        cv2.putText(
            frame,
            timestamp,
            (w - time_size[0] - 10, h - 12),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (200, 200, 200),
            2
        )
        
        return frame
    
    
    def _save_capture(self, frame_bgr, detections, reason=""):
        """
        Save captured frame to disk
        
        Args:
            frame_bgr: Annotated frame in BGR format (ready to save)
            detections: List of detection dicts
            reason: Capture reason for logging
        """
        try:
            # Generate filename with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'{self.captures_dir}/webcam_{timestamp}.jpg'
            
            # Add metadata overlay (optional)
            frame_with_meta = frame_bgr.copy()
            
            # Save file (already BGR, no conversion needed)
            success = cv2.imwrite(filename, frame_with_meta, [cv2.IMWRITE_JPEG_QUALITY, 95])
            
            if not success:
                raise IOError(f"Failed to write image to {filename}")
            
            # Emit signal with detections & annotated frame
            self.capture_saved.emit(filename, detections, frame_bgr)
            
            # Enhanced logging
            class_list = [det['class'] for det in detections]
            logger.info(
                f"Capture saved: {os.path.basename(filename)}\n"
                f"  Classes: {class_list}\n"
                f"  Count: {len(detections)}\n"
                f"  Reason: {reason}"
            )
            
        except Exception as e:
            error_msg = f"Error saving capture: {str(e)}"
            logger.error(error_msg, exc_info=True)
            self.error_occurred.emit(error_msg)
    
    
    # ========================================================================
    # PUBLIC CONTROL METHODS (called from GUI thread)
    # ========================================================================
    
    def stop(self):
        """Stop thread gracefully"""
        logger.info("Stopping camera thread...")
        self.running = False
        # Thread will exit loop and cleanup
    
    
    def trigger_capture(self):
        """Trigger manual capture (called from GUI)"""
        self.manual_capture_triggered = True
        logger.debug("Manual capture flag set")
    
    
    def set_confidence(self, conf):
        """
        Set confidence threshold (thread-safe)
        
        Args:
            conf: Float between 0 and 1
        """
        with self._lock:
            if 0.0 <= conf <= 1.0:
                self.confidence = conf
                logger.debug(f"Confidence threshold set to {conf:.2f}")
            else:
                logger.warning(f"Invalid confidence value: {conf}")
    
    
    def set_auto_capture(self, enabled):
        """
        Enable/disable auto-capture (thread-safe)
        
        Args:
            enabled: Boolean
        """
        with self._lock:
            self.auto_capture_enabled = bool(enabled)
            logger.debug(f"Auto-capture {'enabled' if enabled else 'disabled'}")
    
    
    def set_display_options(self, show_boxes, show_labels, show_conf):
        """
        Set display options (thread-safe)
        
        Args:
            show_boxes: Show bounding boxes
            show_labels: Show class labels
            show_conf: Show confidence scores
        """
        with self._lock:
            self.show_boxes = bool(show_boxes)
            self.show_labels = bool(show_labels)
            self.show_conf = bool(show_conf)
            logger.debug(f"Display options: boxes={show_boxes}, labels={show_labels}, conf={show_conf}")
    
    
    def set_capture_cooldown(self, seconds):
        """
        Set capture cooldown time (thread-safe)
        
        Args:
            seconds: Cooldown time in seconds
        """
        with self._lock:
            if seconds > 0:
                self.capture_cooldown = float(seconds)
                logger.debug(f"Capture cooldown set to {seconds}s")
    
    
    def reset_session_stats(self):
        """Reset session statistics"""
        self.detected_classes_current_session.clear()
        self.class_first_seen.clear()
        self.capture_count = 0
        self.total_frames_processed = 0
        self.total_detections = 0
        logger.debug("Session stats reset")
    
    
    def get_session_stats(self):
        """
        Get current session statistics
        
        Returns:
            dict: Session statistics
        """
        session_duration = time.time() - self.session_start_time if self.session_start_time else 0
        
        return {
            'duration': session_duration,
            'frames_processed': self.total_frames_processed,
            'total_detections': self.total_detections,
            'captures': self.capture_count,
            'unique_classes': len(self.detected_classes_current_session),
            'avg_fps': self.total_frames_processed / session_duration if session_duration > 0 else 0
        }


# ============================================================================
# END OF FILE
# ============================================================================