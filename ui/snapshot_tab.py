"""
Snapshot Tab - Camera chụp 1 lần
Updated with new design system
Features: Open camera → capture → close camera → detect
"""

import logging
import time
from datetime import datetime

import cv2
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QMessageBox, QGroupBox, QScrollArea, QFileDialog,
    QSplitter, QListWidget
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QImage, QPixmap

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
from ui.widgets.metric_card import MetricRow, InferenceCard, DetectionCard
from ui.widgets.detection_box import DetectionList
from ui.widgets.image_viewer import ImageViewerDialog

# Setup logger
logger = logging.getLogger(__name__)


class SnapshotTab(QWidget):
    """
    Snapshot Tab - Camera chụp ảnh 1 lần
    
    Features:
    - Open camera preview với crosshair
    - Capture single frame
    - Auto close camera after capture
    - Lower confidence threshold (0.35) cho camera quality
    - Scrollable results area
    - Before/After comparison
    - Retry and Save options
    
    Optimizations:
    - Proper resource cleanup
    - Thread-safe operations
    - Error handling
    - Memory efficient
    """
    
    # Signals
    snapshot_captured = pyqtSignal(dict)  # Emit: {source, detections, image, time, confidence}
    
    def __init__(self, detector, parent=None):
        """
        Initialize snapshot tab
        
        Args:
            detector: YOLODetector instance
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.detector = detector
        self.camera = None
        self.camera_active = False
        self.captured_frame = None
        self.result_frame = None
        
        # Timer for preview updates (30ms = ~33 FPS)
        self.preview_timer = QTimer()
        self.preview_timer.timeout.connect(self.update_preview)
        self.preview_timer.setInterval(30)
        
        # Camera settings
        self.camera_index = 0
        self.preview_width = 1280
        self.preview_height = 720
        self.confidence_threshold = 0.35  # Lower for camera quality
        
        # LIVE DETECTION - NEW
        self.frame_count = 0
        self.skip_frames = 2  # Process every 3rd frame for performance
        self.is_ready = False  # Sẵn sàng chụp hay chưa
        self.num_detections = 0
        self.last_detection_boxes = []  # Cache detection boxes
        
        self.setup_ui()
        
        logger.info("SnapshotTab initialized")
    
    def setup_ui(self):
        """Setup UI with 70-30 horizontal layout"""
        
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(Spacing.SM, Spacing.SM, Spacing.SM, Spacing.SM)
        main_layout.setSpacing(Spacing.SM)
        
        # ========== HEADER ==========
        header = QLabel("CAMERA SNAPSHOT")
        header.setFont(Fonts.heading(Typography.SIZE_XL))
        header.setStyleSheet(f"""
            color: {Colors.PRIMARY};
            padding: 8px;
            border-bottom: 2px solid {Colors.PRIMARY};
        """)
        header.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(header)
        
        # ========== MAIN SPLITTER (70-30) ==========
        splitter = QSplitter(Qt.Horizontal)
        splitter.setStyleSheet(f"""
            QSplitter::handle {{
                background-color: {Colors.GRAY_600};
                width: 3px;
            }}
        """)
        
        # === LEFT: CAMERA PREVIEW (70%) ===
        preview_widget = QWidget()
        preview_layout = QVBoxLayout()
        preview_layout.setContentsMargins(0, 0, Spacing.SM, 0)
        preview_layout.setSpacing(Spacing.SM)
        
        # Camera display
        self.camera_label = QLabel("Nhan 'Mo Camera' de bat dau")
        self.camera_label.setAlignment(Qt.AlignCenter)
        self.camera_label.setMinimumSize(640, 480)
        self.camera_label.setStyleSheet(f"""
            background-color: {Colors.GRAY_900};
            border: 2px solid {Colors.GRAY_600};
            border-radius: 8px;
            color: {Colors.TEXT_SECONDARY};
            font-size: 16px;
        """)
        self.camera_label.setFont(Fonts.heading(Typography.SIZE_LG))
        preview_layout.addWidget(self.camera_label, 1)
        
        # Camera controls
        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(Spacing.SM)
        
        self.btn_open_camera = QPushButton("Mo Camera")
        self.btn_open_camera.setMinimumHeight(40)
        self.btn_open_camera.setStyleSheet(StyleSheets.button_success(40))
        self.btn_open_camera.clicked.connect(self.open_camera)
        
        self.btn_capture = QPushButton("CHUP NGAY")
        self.btn_capture.setMinimumHeight(40)
        self.btn_capture.setStyleSheet(StyleSheets.button_primary(40))
        self.btn_capture.setEnabled(False)
        self.btn_capture.clicked.connect(self.capture_snapshot)
        
        self.btn_close_camera = QPushButton("Dong Camera")
        self.btn_close_camera.setMinimumHeight(40)
        self.btn_close_camera.setStyleSheet(StyleSheets.button_danger(40))
        self.btn_close_camera.setEnabled(False)
        self.btn_close_camera.clicked.connect(self.close_camera)
        
        controls_layout.addWidget(self.btn_open_camera)
        controls_layout.addWidget(self.btn_capture)
        controls_layout.addWidget(self.btn_close_camera)
        preview_layout.addLayout(controls_layout)
        
        preview_widget.setLayout(preview_layout)
        splitter.addWidget(preview_widget)
        
        # === RIGHT: RESULTS PANEL (30%) với ScrollArea ===
        results_scroll = QScrollArea()
        results_scroll.setWidgetResizable(True)
        results_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        results_scroll.setStyleSheet(f"""
            QScrollArea {{
                border: none;
                background-color: transparent;
            }}
            QScrollBar:vertical {{
                background-color: {Colors.GRAY_800};
                width: 8px;
                border-radius: 4px;
            }}
            QScrollBar::handle:vertical {{
                background-color: {Colors.GRAY_600};
                border-radius: 4px;
                min-height: 30px;
            }}
        """)
        
        results_container = QWidget()
        self.results_layout = QVBoxLayout()
        self.results_layout.setContentsMargins(Spacing.SM, 0, 0, 0)
        self.results_layout.setSpacing(Spacing.SM)
        
        # === SECTION 1: TRANG THAI ===
        status_group = QGroupBox("TRANG THAI")
        status_group.setFont(Fonts.heading(Typography.SIZE_MD))
        status_group.setStyleSheet(f"""
            QGroupBox {{
                color: {Colors.PRIMARY};
                border: 1px solid {Colors.GRAY_600};
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 12px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }}
        """)
        status_layout = QVBoxLayout()
        self.status_label = QLabel("Camera chua mo")
        self.status_label.setFont(Fonts.body())
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet(f"""
            padding: 8px;
            background-color: {Colors.GRAY_800};
            border-radius: 4px;
            color: {Colors.TEXT_SECONDARY};
        """)
        status_layout.addWidget(self.status_label)
        status_group.setLayout(status_layout)
        self.results_layout.addWidget(status_group)
        
        # === SECTION 2: KET QUA DETECTION ===
        detection_group = QGroupBox("KET QUA DETECTION")
        detection_group.setFont(Fonts.heading(Typography.SIZE_MD))
        detection_group.setStyleSheet(f"""
            QGroupBox {{
                color: {Colors.SUCCESS};
                border: 1px solid {Colors.GRAY_600};
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 12px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }}
        """)
        detection_layout = QVBoxLayout()
        self.detection_label = QLabel("Chua co ket qua")
        self.detection_label.setFont(Fonts.mono())
        self.detection_label.setWordWrap(True)
        self.detection_label.setMinimumHeight(100)
        self.detection_label.setStyleSheet(f"""
            padding: 8px;
            background-color: {Colors.GRAY_900};
            border-radius: 4px;
            color: {Colors.SUCCESS};
            font-size: 11px;
        """)
        detection_layout.addWidget(self.detection_label)
        detection_group.setLayout(detection_layout)
        self.results_layout.addWidget(detection_group)
        
        # === SECTION 3: DANH SACH BIEN ===
        signs_group = QGroupBox("DANH SACH BIEN")
        signs_group.setFont(Fonts.heading(Typography.SIZE_MD))
        signs_group.setStyleSheet(f"""
            QGroupBox {{
                color: {Colors.WARNING};
                border: 1px solid {Colors.GRAY_600};
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 12px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }}
        """)
        signs_layout = QVBoxLayout()
        self.signs_list = QListWidget()
        self.signs_list.setMinimumHeight(120)
        self.signs_list.setMaximumHeight(200)
        self.signs_list.setStyleSheet(f"""
            QListWidget {{
                background-color: {Colors.GRAY_900};
                border: none;
                border-radius: 4px;
            }}
            QListWidget::item {{
                padding: 6px;
                border-bottom: 1px solid {Colors.GRAY_700};
            }}
            QListWidget::item:selected {{
                background-color: {Colors.PRIMARY}30;
            }}
        """)
        signs_layout.addWidget(self.signs_list)
        signs_group.setLayout(signs_layout)
        self.results_layout.addWidget(signs_group)
        
        # === SECTION 4: ACTIONS ===
        actions_group = QGroupBox("THAO TAC")
        actions_group.setFont(Fonts.heading(Typography.SIZE_MD))
        actions_group.setStyleSheet(f"""
            QGroupBox {{
                color: {Colors.TEXT_PRIMARY};
                border: 1px solid {Colors.GRAY_600};
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 12px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }}
        """)
        actions_layout = QHBoxLayout()
        
        self.btn_save = QPushButton("Luu Anh")
        self.btn_save.setEnabled(False)
        self.btn_save.setMinimumHeight(35)
        self.btn_save.setStyleSheet(StyleSheets.button_primary(35))
        self.btn_save.clicked.connect(lambda: self.save_result(self.last_annotated_image) if hasattr(self, 'last_annotated_image') else None)
        
        self.btn_retry = QPushButton("Chup Lai")
        self.btn_retry.setEnabled(False)
        self.btn_retry.setMinimumHeight(35)
        self.btn_retry.setStyleSheet(StyleSheets.button_success(35))
        self.btn_retry.clicked.connect(self.retry_capture)
        
        actions_layout.addWidget(self.btn_save)
        actions_layout.addWidget(self.btn_retry)
        actions_group.setLayout(actions_layout)
        self.results_layout.addWidget(actions_group)
        
        # Stretch at bottom
        self.results_layout.addStretch()
        
        results_container.setLayout(self.results_layout)
        results_scroll.setWidget(results_container)
        splitter.addWidget(results_scroll)
        
        # Set sizes: 70% preview, 30% results
        splitter.setSizes([700, 300])
        splitter.setStretchFactor(0, 7)
        splitter.setStretchFactor(1, 3)
        
        main_layout.addWidget(splitter, 1)
        self.setLayout(main_layout)
        
        # Initialize results scroll for legacy compatibility
        self.results_scroll = results_scroll
        self.results_widget = results_container
    
    def create_tips_box(self):
        """Create tips groupbox"""
        tips_group = QGroupBox("💡 Tips để nhận dạng tốt")
        tips_group.setStyleSheet(StyleSheets.groupbox())
        tips_layout = QVBoxLayout()
        
        tips_text = """
• <b>CHỜ CHỮ "SẴN SÀNG" MÀU XANH</b> xuất hiện trên preview
• <b>Giữ biển báo rõ ràng</b> trong khung hình (30-50%)
• <b>Đảm bảo đủ ánh sáng</b> - tránh ngược sáng
• <b>Khoảng cách phù hợp</b> (30-70cm)
• <b>Khi thấy "SẴN SÀNG"</b> → Bấm nút "CHỤP NGAY"
• <b>⚡ LIVE PREVIEW:</b> Hệ thống tự động phát hiện biển báo real-time
        """
        
        tips_label = QLabel(tips_text)
        tips_label.setFont(Fonts.small())
        tips_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        tips_label.setWordWrap(True)
        
        tips_layout.addWidget(tips_label)
        tips_group.setLayout(tips_layout)
        
        return tips_group
    
    def create_camera_preview(self):
        """Create camera preview groupbox"""
        preview_group = QGroupBox("🎥 Preview")
        preview_group.setStyleSheet(StyleSheets.groupbox())
        preview_layout = QVBoxLayout()
        preview_layout.setSpacing(Spacing.SM)
        
        # Camera display
        self.camera_label = QLabel("📷 Nhấn 'Mở Camera' để bắt đầu")
        self.camera_label.setAlignment(Qt.AlignCenter)
        self.camera_label.setMinimumSize(640, 480)
        self.camera_label.setMaximumHeight(500)
        self.camera_label.setStyleSheet(StyleSheets.camera_display())
        self.camera_label.setFont(Fonts.heading(Typography.SIZE_LG))
        
        # Camera controls
        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(Spacing.SM)
        
        self.btn_open_camera = QPushButton("📹 Mở Camera")
        self.btn_open_camera.setMinimumHeight(45)
        self.btn_open_camera.setStyleSheet(StyleSheets.button_success(45))
        self.btn_open_camera.clicked.connect(self.open_camera)
        
        self.btn_capture = QPushButton("📸 CHỤP NGAY")
        self.btn_capture.setMinimumHeight(45)
        self.btn_capture.setStyleSheet(StyleSheets.button_primary(45))
        self.btn_capture.setEnabled(False)
        self.btn_capture.clicked.connect(self.capture_snapshot)
        self.btn_capture.setToolTip("Chỉ chụp được khi phát hiện biển báo (chữ 'SẴN SÀNG' màu xanh)")
        
        self.btn_close_camera = QPushButton("⏹️ Đóng Camera")
        self.btn_close_camera.setMinimumHeight(45)
        self.btn_close_camera.setStyleSheet(StyleSheets.button_danger(45))
        self.btn_close_camera.setEnabled(False)
        self.btn_close_camera.clicked.connect(self.close_camera)
        
        controls_layout.addWidget(self.btn_open_camera)
        controls_layout.addWidget(self.btn_capture)
        controls_layout.addWidget(self.btn_close_camera)
        
        preview_layout.addWidget(self.camera_label)
        preview_layout.addLayout(controls_layout)
        preview_group.setLayout(preview_layout)
        
        return preview_group
    
    # ========================================================================
    # CAMERA OPERATIONS
    # ========================================================================
    
    def open_camera(self):
        """Open camera for preview"""
        try:
            logger.info(f"Opening camera index {self.camera_index}")
            
            # Try to open camera
            self.camera = cv2.VideoCapture(self.camera_index)
            
            if not self.camera.isOpened():
                logger.error("Camera failed to open")
                QMessageBox.critical(
                    self,
                    "Lỗi Camera",
                    "Không thể mở camera!\n\n"
                    "Kiểm tra:\n"
                    "• Camera đã kết nối\n"
                    "• Ứng dụng khác đang dùng camera\n"
                    "• Driver camera đã cài đặt"
                )
                return
            
            # Set camera properties
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.preview_width)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.preview_height)
            self.camera.set(cv2.CAP_PROP_FPS, 30)
            
            # Reset state
            self.frame_count = 0
            self.is_ready = False
            self.num_detections = 0
            self.last_detection_boxes = []
            
            # Update state
            self.camera_active = True
            self.btn_open_camera.setEnabled(False)
            self.btn_capture.setEnabled(False)  # Will be enabled when detection occurs
            self.btn_close_camera.setEnabled(True)
            
            # Start preview timer
            self.preview_timer.start()
            
            self.camera_label.setText("")
            logger.info("Camera preview started")
            
        except Exception as e:
            logger.error(f"Error opening camera: {e}", exc_info=True)
            QMessageBox.critical(
                self,
                "Lỗi",
                f"Lỗi mở camera:\n{str(e)}"
            )
    
    def update_preview(self):
        """Update camera preview với LIVE DETECTION và READINESS INDICATOR"""
        if not self.camera_active or self.camera is None:
            return
        
        try:
            ret, frame = self.camera.read()
            
            if not ret or frame is None:
                logger.warning("Failed to read frame from camera")
                return
            
            # Convert to RGB for display
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w = rgb_frame.shape[:2]
            
            # =============================================
            # LIVE DETECTION (skip frames for performance)
            # =============================================
            self.frame_count += 1
            if self.frame_count % (self.skip_frames + 1) == 0:
                try:
                    detections, _, _ = self.detector.detect(
                        frame,
                        conf_threshold=0.25,  # Lower threshold for preview
                        iou_threshold=0.45
                    )
                    
                    self.num_detections = len(detections) if detections else 0
                    self.is_ready = self.num_detections > 0
                    self.last_detection_boxes = detections if detections else []
                    
                except Exception as e:
                    logger.warning(f"Detection error in preview: {e}")
                    self.is_ready = False
                    self.num_detections = 0
                    self.last_detection_boxes = []
            
            # =============================================
            # DRAW DETECTION BOXES (from cached results)
            # =============================================
            try:
                for det in self.last_detection_boxes:
                    # Safely extract detection info
                    bbox = det.get('bbox', None)
                    if bbox is None or len(bbox) != 4:
                        continue

                    x1, y1, x2, y2 = map(int, bbox)
                    conf = det.get('confidence', 0.0)
                    name = det.get('class', 'Unknown')

                    # Draw box
                    color = (0, 255, 0)  # Green
                    cv2.rectangle(rgb_frame, (x1, y1), (x2, y2), color, 2)

                    # Draw label background
                    label = f"{name} {conf:.2f}"
                    (label_w, label_h), _ = cv2.getTextSize(
                        label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
                    )
                    cv2.rectangle(
                        rgb_frame,
                        (x1, y1 - label_h - 8),
                        (x1 + label_w + 4, y1),
                        color,
                        -1
                    )

                    # Draw label text
                    cv2.putText(
                        rgb_frame,
                        label,
                        (x1 + 2, y1 - 4),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        (255, 255, 255),
                        1,
                        cv2.LINE_AA
                    )
            except Exception as e:
                logger.warning(f"Error drawing detection boxes: {e}")
                # Continue without drawing boxes
            
            # =============================================
            # DRAW READINESS INDICATOR (like web version)
            # =============================================
            indicator_h = 60
            indicator_y = h - indicator_h - 10
            
            if self.is_ready:
                # GREEN - SẴN SÀNG
                color = (0, 200, 0)
                bg_color = (0, 150, 0)
                text = f"SAN SANG CHUP! ({self.num_detections} bien bao)"
                # Enable capture button
                if not self.btn_capture.isEnabled():
                    self.btn_capture.setEnabled(True)
            else:
                # ORANGE - CHƯA SẴN SÀNG
                color = (255, 165, 0)
                bg_color = (200, 100, 0)
                text = "CHUA SAN SANG - Tim bien bao..."
                # Disable capture button
                if self.btn_capture.isEnabled():
                    self.btn_capture.setEnabled(False)
            
            # Draw semi-transparent background panel
            overlay = rgb_frame.copy()
            cv2.rectangle(
                overlay,
                (10, indicator_y),
                (w - 10, h - 10),
                bg_color,
                -1
            )
            cv2.addWeighted(overlay, 0.7, rgb_frame, 0.3, 0, rgb_frame)
            
            # Draw border
            cv2.rectangle(
                rgb_frame,
                (10, indicator_y),
                (w - 10, h - 10),
                color,
                2
            )
            
            # Draw readiness text (centered)
            font_scale = 0.8
            thickness = 2
            (text_w, text_h), _ = cv2.getTextSize(
                text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness
            )
            text_x = (w - text_w) // 2
            text_y = indicator_y + (indicator_h + text_h) // 2
            
            cv2.putText(
                rgb_frame,
                text,
                (text_x, text_y),
                cv2.FONT_HERSHEY_SIMPLEX,
                font_scale,
                (255, 255, 255),
                thickness,
                cv2.LINE_AA
            )
            
            # =============================================
            # DRAW FPS COUNTER (top right)
            # =============================================
            fps_text = f"FPS: {1000 / 30:.1f}"  # Based on timer interval
            cv2.putText(
                rgb_frame,
                fps_text,
                (w - 120, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2,
                cv2.LINE_AA
            )
            
            # =============================================
            # CONVERT TO QPIXMAP AND DISPLAY
            # =============================================
            h, w, ch = rgb_frame.shape
            bytes_per_line = ch * w
            qt_image = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(qt_image)
            
            # Scale to fit label
            scaled = pixmap.scaled(
                self.camera_label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            
            self.camera_label.setPixmap(scaled)
            
            # =============================================
            # UPDATE RESULTS PANEL REALTIME
            # =============================================
            if hasattr(self, 'status_label'):
                if self.is_ready:
                    self.status_label.setText(f"SAN SANG CHUP!\nPhat hien {self.num_detections} bien bao")
                    self.status_label.setStyleSheet(f"""
                        padding: 8px;
                        background-color: {Colors.SUCCESS}20;
                        border-radius: 4px;
                        color: {Colors.SUCCESS};
                    """)
                else:
                    self.status_label.setText("Dang tim kiem bien bao...")
                    self.status_label.setStyleSheet(f"""
                        padding: 8px;
                        background-color: {Colors.GRAY_800};
                        border-radius: 4px;
                        color: {Colors.TEXT_SECONDARY};
                    """)
            
            if hasattr(self, 'signs_list') and self.last_detection_boxes:
                self.signs_list.clear()
                for det in self.last_detection_boxes[:5]:  # Max 5 items
                    name = det.get('class', 'Unknown')
                    conf = det.get('confidence', 0)
                    self.signs_list.addItem(f"{name} ({conf:.1%})")
            
        except Exception as e:
            logger.error(f"Error in update_preview: {e}", exc_info=True)
    
    def capture_snapshot(self):
        """Capture single frame and process"""
        if not self.camera_active or self.camera is None:
            logger.warning("Capture called but camera not active")
            return
        
        try:
            logger.info("Capturing snapshot...")
            
            # Capture frame
            ret, frame = self.camera.read()
            
            if not ret or frame is None:
                logger.error("Failed to capture frame")
                QMessageBox.warning(self, "Lỗi", "Không thể chụp ảnh!")
                return
            
            self.captured_frame = frame.copy()
            
            # Close camera immediately
            self.close_camera()
            
            # Show processing message
            self.camera_label.setText("⏳ Đang xử lý...")
            
            # Run detection
            start_time = time.time()
            
            detections, annotated, inference_time = self.detector.detect(
                frame,
                conf_threshold=self.confidence_threshold,
                iou_threshold=0.45
            )
            
            total_time = (time.time() - start_time) * 1000  # ms
            
            self.result_frame = annotated
            
            logger.info(f"Snapshot processed: {len(detections)} detections, {total_time:.1f}ms")
            
            # Display results
            self.display_results(
                frame, 
                annotated, 
                detections, 
                total_time, 
                self.confidence_threshold
            )
            
            # Emit signal for history
            self.snapshot_captured.emit({
                'source': 'snapshot',
                'detections': detections,
                'image': annotated,
                'time': total_time,
                'confidence': self.confidence_threshold
            })
            
        except Exception as e:
            logger.error(f"Error capturing snapshot: {e}", exc_info=True)
            QMessageBox.critical(
                self,
                "Lỗi",
                f"Lỗi xử lý ảnh:\n{str(e)}"
            )
            self.close_camera()
    
    def close_camera(self):
        """Close camera and cleanup"""
        try:
            if self.camera is not None:
                logger.info("Closing camera")
                self.preview_timer.stop()
                self.camera.release()
                self.camera = None
            
            self.camera_active = False
            self.is_ready = False
            self.num_detections = 0
            self.last_detection_boxes = []
            
            self.btn_open_camera.setEnabled(True)
            self.btn_capture.setEnabled(False)
            self.btn_close_camera.setEnabled(False)
            
        except Exception as e:
            logger.error(f"Error closing camera: {e}")
    
    # ========================================================================
    # RESULTS DISPLAY
    # ========================================================================
    
    def display_results(self, original, annotated, detections, total_time, conf_used):
        """Display detection results in scrollable area"""
        
        # Clear previous results
        for i in reversed(range(self.results_layout.count())): 
            widget = self.results_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        # ========== IMAGES COMPARISON ==========
        images_layout = QHBoxLayout()
        images_layout.setSpacing(Spacing.SM)
        
        captured_group = self.create_image_display(
            original, "📷 Ảnh đã chụp"
        )
        
        result_group = self.create_image_display(
            annotated, "✅ Kết quả", 
            time_ms=total_time,
            conf=conf_used
        )
        
        images_layout.addWidget(captured_group)
        images_layout.addWidget(result_group)
        
        # ========== METRICS ROW ==========
        metrics_row = MetricRow()
        
        det_card = DetectionCard()
        det_card.update_count(len(detections))
        
        inf_card = InferenceCard()
        inf_card.update_time(total_time)
        
        metrics_row.add_card(det_card)
        metrics_row.add_card(inf_card)
        
        if len(detections) > 0:
            avg_conf = sum(d['confidence'] for d in detections) / len(detections)
            # You can add ConfidenceCard if available
        
        metrics_row.add_stretch()
        
        # ========== DETECTION DETAILS ==========
        if len(detections) > 0:
            details_label = QLabel("CHI TIẾT DETECTION")
            details_label.setFont(Fonts.heading(Typography.SIZE_LG))
            details_label.setStyleSheet(f"""
                color: {Colors.TEXT_PRIMARY}; 
                padding: {Spacing.SM}px 0;
            """)
            
            detection_list = DetectionList()
            detection_list.setMaximumHeight(250)
            detection_list.add_detections(detections)
            
            self.results_layout.addLayout(images_layout)
            self.results_layout.addWidget(metrics_row)
            self.results_layout.addWidget(details_label)
            self.results_layout.addWidget(detection_list)
            
        else:
            # No detection - show warning
            self.results_layout.addLayout(images_layout)
            self.results_layout.addWidget(metrics_row)
            
            warning_label = QLabel(
                "⚠️ Không phát hiện biển báo\n\n"
                "Gợi ý:\n"
                "• Chụp lại với biển báo gần hơn (30-70cm)\n"
                "• Bật đèn hoặc chụp ở nơi sáng hơn\n"
                "• Giữ camera thẳng góc với biển báo\n"
                "• Giữ máy ổn định khi chụp\n"
                "• Đảm bảo biển báo không bị che khuất\n"
                f"• Đã dùng confidence threshold: {conf_used:.2f}"
            )
            warning_label.setFont(Fonts.body())
            warning_label.setStyleSheet(f"""
                color: {Colors.WARNING};
                background-color: {Colors.WARNING_BG};
                padding: {Spacing.LG}px;
                border-radius: 8px;
                border-left: 4px solid {Colors.WARNING};
            """)
            warning_label.setWordWrap(True)
            self.results_layout.addWidget(warning_label)
        
        # ========== ACTION BUTTONS ==========
        action_layout = QHBoxLayout()
        action_layout.setSpacing(Spacing.SM)
        
        btn_retry = QPushButton("🔄 Chụp lại")
        btn_retry.setMinimumHeight(45)
        btn_retry.setStyleSheet(StyleSheets.button_primary(45))
        btn_retry.clicked.connect(self.retry_capture)
        
        btn_save = QPushButton("💾 Lưu kết quả")
        btn_save.setMinimumHeight(45)
        btn_save.setStyleSheet(StyleSheets.button_success(45))
        btn_save.clicked.connect(lambda: self.save_result(annotated))
        
        action_layout.addWidget(btn_retry)
        action_layout.addWidget(btn_save)
        action_layout.addStretch()
        
        self.results_layout.addLayout(action_layout)
        
        # Show results and scroll to top
        self.results_scroll.setVisible(True)
        self.results_scroll.verticalScrollBar().setValue(0)
        
        # Update camera label
        self.camera_label.setText("📷 Nhấn 'Mở Camera' để chụp lại")
    
    def create_image_display(self, image, title, time_ms=None, conf=None):
        """Create image display groupbox"""
        
        group = QGroupBox(title)
        group.setStyleSheet(StyleSheets.groupbox())
        layout = QVBoxLayout()
        layout.setSpacing(Spacing.SM)
        
        # Image label
        image_label = QLabel()
        image_label.setAlignment(Qt.AlignCenter)
        image_label.setMinimumSize(350, 250)
        image_label.setMaximumSize(400, 300)
        image_label.setStyleSheet(StyleSheets.camera_display())
        
        # Convert and display
        h, w = image.shape[:2]
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        qt_image = QImage(rgb.data, w, h, 3 * w, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)
        
        scaled = pixmap.scaled(350, 250, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        image_label.setPixmap(scaled)
        
        # Make clickable
        image_label.mousePressEvent = lambda e: self.view_full_image(image, title)
        
        # Info label
        info_text = f"Size: {w}×{h}px"
        if time_ms is not None:
            info_text += f"  |  ⏱️ {time_ms:.1f}ms"
        if conf is not None:
            info_text += f"  |  🎯 Conf: {conf:.2f}"
        
        info_label = QLabel(info_text)
        info_label.setAlignment(Qt.AlignCenter)
        info_label.setFont(Fonts.small())
        info_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        
        # View button
        btn_view = QPushButton("👁️ Xem đầy đủ")
        btn_view.setMinimumHeight(35)
        btn_view.setStyleSheet(StyleSheets.button_secondary(35))
        btn_view.clicked.connect(lambda: self.view_full_image(image, title))
        
        layout.addWidget(image_label)
        layout.addWidget(info_label)
        layout.addWidget(btn_view)
        
        group.setLayout(layout)
        return group
    
    # ========================================================================
    # USER ACTIONS
    # ========================================================================
    
    def view_full_image(self, image, title):
        """Open full image viewer with zoom"""
        try:
            viewer = ImageViewerDialog(image, title, self)
            viewer.exec_()
        except Exception as e:
            logger.error(f"Error opening image viewer: {e}")
    
    def retry_capture(self):
        """Retry capture - open camera again"""
        logger.info("Retry capture requested")
        
        # Hide results
        self.results_scroll.setVisible(False)
        
        # Clear camera display
        self.camera_label.clear()
        self.camera_label.setText("📷 Nhấn 'Mở Camera' để bắt đầu")
        
        # Auto open camera
        self.open_camera()
    
    def save_result(self, image):
        """Save result image to file"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            default_name = f"snapshot_{timestamp}.jpg"
            
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Lưu ảnh kết quả",
                default_name,
                "Images (*.jpg *.jpeg *.png)"
            )
            
            if file_path:
                cv2.imwrite(file_path, image)
                logger.info(f"Result saved to: {file_path}")
                QMessageBox.information(
                    self,
                    "Thành công",
                    f"Đã lưu ảnh:\n{file_path}"
                )
        
        except Exception as e:
            logger.error(f"Error saving result: {e}", exc_info=True)
            QMessageBox.critical(
                self,
                "Lỗi",
                f"Không thể lưu ảnh:\n{str(e)}"
            )
    
    # ========================================================================
    # CLEANUP
    # ========================================================================
    
    def cleanup(self):
        """Cleanup resources when tab is closed"""
        logger.info("Cleaning up SnapshotTab")
        self.close_camera()


# =====================================================
# END OF FILE
# =====================================================