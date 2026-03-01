"""
Local Camera Tab - Live Detection with Auto-Capture
Updated with UNIQUE CLASS TRACKING - Only capture each sign type once
"""

import logging
import os
from datetime import datetime
from pathlib import Path

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGroupBox, QSlider, QCheckBox, QTextEdit, QScrollArea, QMessageBox
)
from PyQt5.QtCore import Qt, pyqtSignal, QThread, QTimer
from PyQt5.QtGui import QImage, QPixmap

from core.camera import CameraThread

# Import new styles
from ui.styles import (
    Colors,
    StyleSheets,
    Fonts,
    Spacing,
    Typography,
    apply_shadow
)

# Import custom widgets
from ui.widgets.metric_card import MetricRow, FPSCard, InferenceCard, DetectionCard, CaptureCard

# Setup logger
logger = logging.getLogger(__name__)


class LocalCamTab(QWidget):
    """
    Local Camera Tab - Live detection with smart auto-capture
    
    NEW FEATURE: Unique Class Tracking
    - Only captures each sign type ONCE
    - Avoids duplicate captures
    - Manual reset available
    
    Features:
    - Real-time YOLOv8 detection
    - Smart auto-capture (avoids duplicates)
    - Manual capture button
    - Adjustable confidence threshold
    - Display options (boxes, labels, confidence)
    - Live metrics (FPS, inference time, detections)
    - Session statistics
    - Detection log
    """
    
    # Signals
    webcam_started = pyqtSignal()
    webcam_stopped = pyqtSignal()
    capture_saved = pyqtSignal(str, list, object)  # filename, detections, annotated_frame
    
    def __init__(self, detector, parent=None):
        """
        Initialize webcam tab
        
        Args:
            detector: YOLODetector instance
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.detector = detector
        self.camera_thread = None
        self.is_running = False
        
        # Session statistics
        self.session_captures = 0
        self.session_detections = 0
        self.session_start = None
        
        # ===== NEW: Unique class tracking =====
        self.captured_classes = set()  # {'cam_do_xe', 'toc_do_50', ...}
        self.class_capture_info = {}   # {'cam_do_xe': {'time': datetime, 'confidence': 0.85}}
        
        self.setup_ui()
        
        logger.info("LocalCamTab initialized with unique class tracking")
    
    
    def setup_ui(self):
        """Setup UI with 70-30 split layout like Video Player"""
        from PyQt5.QtWidgets import QSplitter, QListWidget, QListWidgetItem
        
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(Spacing.SM, Spacing.SM, Spacing.SM, Spacing.SM)
        main_layout.setSpacing(Spacing.SM)
        
        # ========== HEADER ==========
        header = QLabel("LIVE CAMERA DETECTION")
        header.setFont(Fonts.heading(Typography.SIZE_XL))
        header.setStyleSheet(StyleSheets.header_label())
        header.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(header)
        
        # ========== 70-30 SPLITTER ==========
        splitter = QSplitter(Qt.Horizontal)
        splitter.setStyleSheet(f"""
            QSplitter::handle {{
                background-color: {Colors.GRAY_300};
                width: 3px;
            }}
        """)
        
        # === LEFT: VIDEO PREVIEW (70%) ===
        left_widget = QWidget()
        left_layout = QVBoxLayout()
        left_layout.setContentsMargins(0, 0, Spacing.SM, 0)
        
        # Video label (camera feed)
        self.camera_label = QLabel("Nhấn 'Bật Camera' để bắt đầu")
        self.camera_label.setAlignment(Qt.AlignCenter)
        self.camera_label.setMinimumSize(640, 400)
        self.camera_label.setStyleSheet(f"""
            QLabel {{
                background-color: {Colors.GRAY_900};
                color: {Colors.GRAY_400};
                border-radius: 8px;
                font-size: 16px;
            }}
        """)
        self.camera_label.setFont(Fonts.heading(Typography.SIZE_LG))
        left_layout.addWidget(self.camera_label, 1)
        
        # Status bar (under video)
        status_layout = QHBoxLayout()
        
        self.auto_capture_label = QLabel("AUTO-CAPTURE: ON")
        self.auto_capture_label.setStyleSheet(f"""
            padding: 4px 8px;
            background-color: {Colors.SUCCESS}30;
            color: {Colors.SUCCESS};
            border-radius: 4px;
            font-weight: bold;
        """)
        
        self.conf_display = QLabel("Conf: 0.40")
        self.conf_display.setStyleSheet(f"""
            padding: 4px 8px;
            background-color: {Colors.PRIMARY}30;
            color: {Colors.PRIMARY};
            border-radius: 4px;
        """)
        
        self.fps_display = QLabel("FPS: --")
        self.fps_display.setStyleSheet(f"""
            padding: 4px 8px;
            background-color: {Colors.WARNING}30;
            color: {Colors.WARNING};
            border-radius: 4px;
        """)
        
        self.session_label = QLabel("Session: Chưa bắt đầu")
        self.session_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        
        status_layout.addWidget(self.auto_capture_label)
        status_layout.addWidget(self.conf_display)
        status_layout.addWidget(self.fps_display)
        status_layout.addStretch()
        status_layout.addWidget(self.session_label)
        left_layout.addLayout(status_layout)
        
        # Control buttons
        btn_layout = QHBoxLayout()
        
        self.btn_start = QPushButton("Bật Camera")
        self.btn_start.setMinimumHeight(45)
        self.btn_start.setStyleSheet(StyleSheets.button_success(45))
        self.btn_start.clicked.connect(self.start_camera)
        
        self.btn_stop = QPushButton("Tắt Camera")
        self.btn_stop.setMinimumHeight(45)
        self.btn_stop.setEnabled(False)
        self.btn_stop.setStyleSheet(StyleSheets.button_danger(45))
        self.btn_stop.clicked.connect(self.stop_camera)
        
        self.btn_capture = QPushButton("Chụp Ngay")
        self.btn_capture.setMinimumHeight(45)
        self.btn_capture.setEnabled(False)
        self.btn_capture.setStyleSheet(StyleSheets.button_primary(45))
        self.btn_capture.clicked.connect(self.manual_capture)
        
        btn_layout.addWidget(self.btn_start)
        btn_layout.addWidget(self.btn_stop)
        btn_layout.addWidget(self.btn_capture)
        left_layout.addLayout(btn_layout)
        
        # Settings row
        settings_layout = QHBoxLayout()
        
        # Confidence slider
        conf_label = QLabel("Độ tin cậy:")
        self.conf_slider = QSlider(Qt.Horizontal)
        self.conf_slider.setMinimum(10)
        self.conf_slider.setMaximum(100)
        self.conf_slider.setValue(40)
        self.conf_slider.setStyleSheet(StyleSheets.slider())
        self.conf_slider.valueChanged.connect(self.update_confidence)
        
        self.conf_value_label = QLabel("0.40")
        self.conf_value_label.setStyleSheet(f"color: {Colors.PRIMARY}; font-weight: bold;")
        
        # Checkboxes
        self.check_auto_capture = QCheckBox("Auto-capture thông minh")
        self.check_auto_capture.setChecked(True)
        self.check_auto_capture.stateChanged.connect(self.toggle_auto_capture)
        
        self.check_show_boxes = QCheckBox("Hiển thị bounding boxes")
        self.check_show_boxes.setChecked(True)
        self.check_show_boxes.stateChanged.connect(self.update_display_options)
        
        self.check_show_labels = QCheckBox("Hiển thị nhãn")
        self.check_show_labels.setChecked(True)
        self.check_show_labels.stateChanged.connect(self.update_display_options)
        
        self.check_show_conf = QCheckBox("Hiển thị confidence")
        self.check_show_conf.setChecked(True)
        self.check_show_conf.stateChanged.connect(self.update_display_options)
        
        settings_layout.addWidget(conf_label)
        settings_layout.addWidget(self.conf_slider)
        settings_layout.addWidget(self.conf_value_label)
        settings_layout.addWidget(self.check_auto_capture)
        left_layout.addLayout(settings_layout)
        
        left_widget.setLayout(left_layout)
        splitter.addWidget(left_widget)
        
        # === RIGHT: RESULTS PANEL (30%) ===
        right_widget = QWidget()
        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(Spacing.SM, 0, 0, 0)
        
        # Title
        title = QLabel("KẾT QUẢ REALTIME")
        title.setFont(Fonts.heading(Typography.SIZE_LG))
        title.setStyleSheet(f"""
            color: {Colors.PRIMARY};
            padding: 8px 0;
            border-bottom: 2px solid {Colors.PRIMARY};
        """)
        right_layout.addWidget(title)
        
        # Metrics
        metrics_widget = QWidget()
        metrics_layout = QVBoxLayout()
        metrics_layout.setContentsMargins(0, Spacing.SM, 0, Spacing.SM)
        
        self.metric_fps = QLabel("FPS: --")
        self.metric_inference = QLabel("Inference: --")
        self.metric_detections = QLabel("Detections: 0")
        
        for label in [self.metric_fps, self.metric_inference, self.metric_detections]:
            label.setStyleSheet(f"""
                padding: 6px;
                background-color: {Colors.GRAY_100};
                border-radius: 4px;
                margin: 2px 0;
            """)
            metrics_layout.addWidget(label)
        
        metrics_widget.setLayout(metrics_layout)
        right_layout.addWidget(metrics_widget)
        
        # Current detections
        det_title = QLabel("BIỂN ĐANG THẤY:")
        det_title.setFont(Fonts.heading(Typography.SIZE_MD))
        det_title.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; padding-top: 8px;")
        right_layout.addWidget(det_title)
        
        self.current_det_label = QLabel("Chưa phát hiện")
        self.current_det_label.setWordWrap(True)
        self.current_det_label.setStyleSheet(f"""
            padding: 10px;
            background-color: {Colors.GRAY_800};
            border-radius: 6px;
            color: {Colors.TEXT_SECONDARY};
            min-height: 80px;
        """)
        right_layout.addWidget(self.current_det_label)
        
        # Captured classes section
        captured_title = QLabel("ĐÃ CHỤP:")
        captured_title.setFont(Fonts.heading(Typography.SIZE_MD))
        captured_title.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; padding-top: 8px;")
        right_layout.addWidget(captured_title)
        
        self.captured_label = QLabel("0/43 loại")
        self.captured_label.setStyleSheet(f"""
            color: {Colors.SUCCESS};
            font-weight: bold;
            font-size: 14px;
        """)
        right_layout.addWidget(self.captured_label)
        
        self.captured_progress = QLabel("")
        self.captured_progress.setStyleSheet(f"color: {Colors.SUCCESS};")
        right_layout.addWidget(self.captured_progress)
        
        self.captured_list = QLabel("Chưa có loại nào")
        self.captured_list.setWordWrap(True)
        self.captured_list.setStyleSheet(f"""
            padding: 8px;
            background-color: {Colors.GRAY_100};
            border-radius: 6px;
            color: {Colors.TEXT_SECONDARY};
            max-height: 100px;
        """)
        right_layout.addWidget(self.captured_list)
        
        # Reset button
        btn_reset = QPushButton("Reset danh sách")
        btn_reset.setMinimumHeight(30)
        btn_reset.setStyleSheet(StyleSheets.button_secondary(30))
        btn_reset.clicked.connect(self.reset_captured_classes)
        right_layout.addWidget(btn_reset)
        
        # Realtime log
        log_title = QLabel("LOG REALTIME:")
        log_title.setFont(Fonts.heading(Typography.SIZE_MD))
        log_title.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; padding-top: 8px;")
        right_layout.addWidget(log_title)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(120)
        self.log_text.setStyleSheet(StyleSheets.text_edit())
        self.log_text.setFont(Fonts.mono(Typography.SIZE_SM))
        right_layout.addWidget(self.log_text)
        
        right_layout.addStretch()
        right_widget.setLayout(right_layout)
        splitter.addWidget(right_widget)
        
        # Set splitter sizes (70-30)
        splitter.setSizes([700, 300])
        main_layout.addWidget(splitter, 1)
        
        # Create dummy metric row for compatibility
        self.metrics_row = QWidget()
        self.fps_card = type('obj', (object,), {'update_fps': lambda self, x: None})()
        self.inference_card = type('obj', (object,), {'update_time': lambda self, x: None})()
        self.detection_card = type('obj', (object,), {'update_count': lambda self, x: None})()
        self.capture_card = type('obj', (object,), {'update_count': lambda self, x: None})()
        
        self.setLayout(main_layout)
    
    
    # =====================================================
    # SETTINGS UPDATE METHODS
    # =====================================================
    
    def update_confidence(self, value):
        """Update confidence threshold"""
        
        confidence = value / 100.0
        self.conf_value_label.setText(f"{confidence:.2f}")
        
        if self.camera_thread:
            self.camera_thread.set_confidence(confidence)
            logger.debug(f"Confidence updated to {confidence:.2f}")
    
    
    def toggle_auto_capture(self, state):
        """Toggle auto-capture"""
        
        enabled = (state == Qt.Checked)
        
        if self.camera_thread:
            self.camera_thread.set_auto_capture(enabled)
        
        status = "bật" if enabled else "tắt"
        self.log(f" Auto-capture: {status}")
        logger.debug(f"Auto-capture: {enabled}")
    
    
    def update_display_options(self):
        """Update display options"""
        
        if self.camera_thread:
            show_boxes = self.check_show_boxes.isChecked()
            show_labels = self.check_show_labels.isChecked()
            show_conf = self.check_show_conf.isChecked()
            
            self.camera_thread.set_display_options(
                show_boxes,
                show_labels,
                show_conf
            )
            
            logger.debug(f"Display options: boxes={show_boxes}, labels={show_labels}, conf={show_conf}")
    
    
    # =====================================================
    # UI UPDATE METHODS
    # =====================================================
    
    def update_session_info(self):
        """Update session info label"""
        
        if self.session_start:
            duration = (datetime.now() - self.session_start).total_seconds()
            mins = int(duration // 60)
            secs = int(duration % 60)
            
            # NEW: Include unique classes count
            unique_count = len(self.captured_classes)
            total_classes = len(self.detector.class_names) if self.detector.class_names else 0
            
            info = (
                f" Session: {mins:02d}:{secs:02d}  |  "
                f" Captures: {self.session_captures}  |  "
                f" Detections: {self.session_detections}  |  "
                f" Unique: {unique_count}/{total_classes}"
            )
            
            self.session_label.setText(info)
    
    
    def log(self, message):
        """
        Add message to log
        
        Args:
            message: Log message string
        """
        try:
            timestamp = datetime.now().strftime("%H:%M:%S")
            self.log_text.append(f"[{timestamp}] {message}")
            
            # Auto scroll to bottom
            scrollbar = self.log_text.verticalScrollBar()
            if scrollbar:
                scrollbar.setValue(scrollbar.maximum())
        
        except Exception as e:
            logger.error(f"Error writing to log: {e}")
    
    
    def clear_log(self):
        """Clear log"""
        self.log_text.clear()
        self.log(" Xóa log")
    
    
    # =====================================================
    # CLEANUP
    # =====================================================
    
    def cleanup(self):
        """Cleanup when closing - call from parent"""
        if self.is_running:
            logger.info("Cleaning up LocalCamTab")
            self.stop_camera()


# =====================================================
# END OF FILE
# ===================================================== CAMERA CONTROL METHODS
    # =====================================================
    
    def start_camera(self):
        """Start camera thread"""
        
        if not self.detector.model:
            QMessageBox.warning(
                self,
                "Cảnh báo",
                "Model chưa được load!"
            )
            return
        
        try:
            # Create camera thread
            self.camera_thread = CameraThread(self.detector, self)
            
            # Set initial settings
            confidence = self.conf_slider.value() / 100.0
            self.camera_thread.set_confidence(confidence)
            self.camera_thread.set_auto_capture(self.check_auto_capture.isChecked())
            self.update_display_options()
            
            # Connect signals
            self.camera_thread.frame_ready.connect(self.update_frame)
            self.camera_thread.detection_made.connect(self.handle_detection)
            
            # Lambda to unpack 3 arguments
            self.camera_thread.capture_saved.connect(
                lambda filename, detections, annotated:
                self.handle_capture(filename, detections, annotated)
            )
            
            self.camera_thread.error_occurred.connect(self.handle_error)
            
            # Start thread
            self.camera_thread.start()
            
            # Update UI
            self.is_running = True
            self.btn_start.setEnabled(False)
            self.btn_stop.setEnabled(True)
            self.btn_capture.setEnabled(True)
            
            # Reset session stats
            self.session_start = datetime.now()
            self.session_captures = 0
            self.session_detections = 0
            
            # NEW: Reset captured classes for new session
            self.captured_classes.clear()
            self.class_capture_info.clear()
            self.update_captured_display()
            
            self.update_session_info()
            self.log("✅ Camera đã bật - Bắt đầu detection")
            
            self.webcam_started.emit()
            
            logger.info("Camera started successfully - captured classes reset")
        
        except Exception as e:
            error_msg = f"Không thể bật camera: {str(e)}"
            logger.error(error_msg, exc_info=True)
            QMessageBox.critical(self, "Lỗi", error_msg)
            self.log(f"❌ Lỗi: {str(e)}")
    
    
    def stop_camera(self):
        """Stop camera thread"""
        
        if self.camera_thread:
            logger.info("Stopping camera thread...")
            self.camera_thread.stop()
            self.camera_thread.wait(3000)  # Wait max 3 seconds
            
            if self.camera_thread.isRunning():
                logger.warning("Camera thread did not stop gracefully")
                self.camera_thread.terminate()
            
            self.camera_thread = None
        
        # Update UI
        self.is_running = False
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.btn_capture.setEnabled(False)
        
        self.camera_label.clear()
        self.camera_label.setText("📹 Camera đã tắt\n\nNhấn 'Bật Camera' để khởi động lại")
        
        # Final session info
        if self.session_start:
            duration = (datetime.now() - self.session_start).total_seconds()
            self.log(
                f"⏹️ Camera đã tắt - Session: {duration:.0f}s "
                f"Captures: {self.session_captures} "
                f"Detections: {self.session_detections}"
            )
            
            # NEW: Log captured classes
            if self.captured_classes:
                captured_list = ', '.join(sorted(self.captured_classes))
                self.log(f"📋 Đã chụp {len(self.captured_classes)} loại: {captured_list}")
        else:
            self.log("⏹️ Camera đã tắt")
        
        self.session_label.setText("⏱️ Session: Đã kết thúc")
        
        self.webcam_stopped.emit()
        
        logger.info(f"Camera stopped - {len(self.captured_classes)} unique classes captured")
    
    
    def manual_capture(self):
        """Trigger manual capture"""
        
        if self.camera_thread:
            self.camera_thread.trigger_capture()
            self.log("📸 Chụp ảnh thủ công")
            logger.debug("Manual capture triggered")
    
    
    # =====================================================
    # SIGNAL HANDLERS
    # =====================================================
    
    def update_frame(self, frame, fps, inference_time, num_detections):
        """
        Update camera frame display
        
        Args:
            frame: RGB numpy array for display
            fps: Current FPS
            inference_time: Inference time in ms
            num_detections: Number of detections
        """
        try:
            # Convert to QPixmap
            h, w, ch = frame.shape
            bytes_per_line = ch * w
            qt_image = QImage(frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(qt_image)
            
            # Scale to fit label
            scaled_pixmap = pixmap.scaled(
                self.camera_label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            
            self.camera_label.setPixmap(scaled_pixmap)
            
            # Update metric cards
            self.fps_card.update_fps(fps)
            self.inference_card.update_time(inference_time)
            self.detection_card.update_count(num_detections)
            
            # Update session info
            self.update_session_info()
        
        except Exception as e:
            logger.error(f"Error updating frame: {e}")
    
    
    def handle_detection(self, detections, frame):
        """
        Handle detection event
        
        Args:
            detections: List of detection dicts
            frame: Original frame (not used here)
        """
        try:
            if len(detections) > 0:
                self.session_detections += len(detections)
                
                # Log first 3 detections
                log_msg = f"[{datetime.now().strftime('%H:%M:%S')}] 🎯 {len(detections)} biển báo:"
                for i, det in enumerate(detections[:3]):
                    log_msg += f"\n  • {det['class']}: {det['confidence']:.1%}"
                
                if len(detections) > 3:
                    log_msg += f"\n  ... và {len(detections) - 3} nữa"
                
                self.log(log_msg)
        
        except Exception as e:
            logger.error(f"Error handling detection: {e}")
    
    
    def handle_capture(self, filename, detections, annotated):
        """
        Handle capture saved event - WITH UNIQUE CLASS FILTERING
        
        Args:
            filename: Path to saved file
            detections: List of detection dicts
            annotated: Annotated frame (BGR numpy array)
        """
        try:
            # ============================================================
            # STEP 1: Filter only NEW classes (not captured yet)
            # ============================================================
            new_detections = []
            duplicate_classes = []
            
            for det in detections:
                class_name = det['class']
                
                if class_name not in self.captured_classes:
                    # NEW class - never captured before
                    new_detections.append(det)
                else:
                    # DUPLICATE class - already captured
                    duplicate_classes.append(class_name)
            
            # ============================================================
            # STEP 2: Check if there are any new classes
            # ============================================================
            if not new_detections:
                # All classes already captured - SKIP
                dup_str = ', '.join(duplicate_classes)
                self.log(f"⏭️ Bỏ qua - Đã chụp: {dup_str}")
                logger.info(f"Capture skipped - all classes already captured: {duplicate_classes}")
                return
            
            # ============================================================
            # STEP 3: Update captured_classes with NEW classes
            # ============================================================
            for det in new_detections:
                class_name = det['class']
                self.captured_classes.add(class_name)
                
                # Save detailed info
                self.class_capture_info[class_name] = {
                    'time': datetime.now(),
                    'confidence': det['confidence'],
                    'filename': os.path.basename(filename)
                }
            
            # ============================================================
            # STEP 4: Update session stats
            # ============================================================
            self.session_captures += 1
            self.capture_card.update_count(self.session_captures)
            
            # ============================================================
            # STEP 5: Update UI display
            # ============================================================
            self.update_captured_display()
            
            # ============================================================
            # STEP 6: Log information
            # ============================================================
            new_classes_str = ', '.join([d['class'] for d in new_detections])
            log_msg = f"✅ Lưu: {os.path.basename(filename)} - {new_classes_str}"
            
            if duplicate_classes:
                dup_str = ', '.join(duplicate_classes)
                log_msg += f"\n   ⏭️ Đã có: {dup_str}"
            
            self.log(log_msg)
            
            # ============================================================
            # STEP 7: Emit signal with ONLY NEW DETECTIONS
            # ============================================================
            self.capture_saved.emit(filename, new_detections, annotated)
            
            logger.info(
                f"Capture processed: {len(new_detections)} new classes, "
                f"{len(duplicate_classes)} duplicates skipped"
            )
        
        except Exception as e:
            logger.error(f"Error handling capture: {e}", exc_info=True)
    
    
    def handle_error(self, error_msg):
        """
        Handle error from camera thread
        
        Args:
            error_msg: Error message string
        """
        self.log(f"❌ Lỗi: {error_msg}")
        
        QMessageBox.critical(
            self,
            "Lỗi Camera",
            error_msg
        )
        
        self.stop_camera()
        
        logger.error(f"Camera error: {error_msg}")
    
    
    # =====================================================
    # NEW: UNIQUE CLASS TRACKING METHODS
    # =====================================================
    
    def update_captured_display(self):
        """Update display of captured classes"""
        try:
            # Calculate totals
            total_classes = len(self.detector.class_names) if self.detector.class_names else 0
            captured_count = len(self.captured_classes)
            
            # Update header
            self.captured_label.setText(f"Đã chụp: {captured_count}/{total_classes} loại")
            
            # Update progress indicator
            if total_classes > 0:
                progress_ratio = captured_count / total_classes
                filled = int(progress_ratio * 10)
                empty = 10 - filled
                progress_str = "●" * filled + "○" * empty
                self.captured_progress.setText(progress_str)
            else:
                self.captured_progress.setText("○○○○○○○○○○")
            
            # Create list display
            if captured_count == 0:
                self.captured_list.setText("Chưa có loại nào được chụp\n\nAuto-capture sẽ chụp khi phát hiện biển báo mới")
            else:
                items = []
                for class_name in sorted(self.captured_classes):
                    info = self.class_capture_info.get(class_name, {})
                    conf = info.get('confidence', 0)
                    time_obj = info.get('time', datetime.now())
                    time_str = time_obj.strftime('%H:%M:%S')
                    
                    items.append(f"✓ {class_name} ({conf:.1%}) - {time_str}")
                
                self.captured_list.setText("\n".join(items))
            
            logger.debug(f"UI updated: {captured_count}/{total_classes} classes captured")
        
        except Exception as e:
            logger.error(f"Error updating captured display: {e}")
    
    
    def reset_captured_classes(self):
        """Reset captured classes list - allows re-capturing all types"""
        try:
            count = len(self.captured_classes)
            
            if count == 0:
                self.log("ℹ️ Danh sách đã trống")
                return
            
            # Confirm dialog
            reply = QMessageBox.question(
                self,
                "Xác nhận Reset",
                f"Xóa {count} loại đã chụp?\n\nSau khi reset, các loại này có thể được chụp lại.",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                self.captured_classes.clear()
                self.class_capture_info.clear()
                
                self.update_captured_display()
                
                self.log(f"🔄 Đã reset {count} loại - Có thể chụp lại tất cả")
                
                logger.info(f"Captured classes reset: {count} classes cleared")
        
        except Exception as e:
            logger.error(f"Error resetting captured classes: {e}")
    
    
    # =====================================================
    #