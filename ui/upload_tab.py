"""
Upload Tab - Upload and detect images/videos
Enhanced with video processing and better display

NEW FEATURES:
- Video upload and processing
- Frame-by-frame detection
- Video preview and progress bar
- Better image display (full size inline)
- Unique class tracking for videos
- Export processed video
"""

import logging
import time
import os
from pathlib import Path
from datetime import datetime

import cv2
import numpy as np
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGroupBox, QCheckBox, QScrollArea, QGridLayout, QFileDialog,
    QMessageBox, QProgressBar, QTextEdit, QComboBox, QSpinBox,
    QListWidget, QListWidgetItem
)
from PyQt5.QtCore import Qt, pyqtSignal, QThread
from PyQt5.QtGui import QImage, QPixmap, QDragEnterEvent, QDropEvent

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
from ui.widgets.metric_card import MetricRow, DetectionCard, InferenceCard
from ui.widgets.detection_box import DetectionList
from ui.widgets.image_viewer import ImageViewerDialog

# Import OCR verifier
try:
    from core.speed_sign_verifier import SpeedSignVerifier
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    logger.warning("OCR verification not available. Install pytesseract for better accuracy.")

# Setup logger
logger = logging.getLogger(__name__)


# =====================================================
# VIDEO PROCESSING THREAD
# =====================================================

class VideoProcessThread(QThread):
    """Thread for processing video files"""
    
    # Signals
    progress_updated = pyqtSignal(int, str)  # progress %, status message
    frame_processed = pyqtSignal(int, int, list)  # frame_num, total_frames, detections
    processing_completed = pyqtSignal(dict)  # results dict
    error_occurred = pyqtSignal(str)
    
    def __init__(self, video_path, detector, output_path, conf_threshold=0.4):
        super().__init__()
        self.video_path = video_path
        self.detector = detector
        self.output_path = output_path
        self.conf_threshold = conf_threshold
        self.running = True
        
    def run(self):
        """Process video"""
        try:
            cap = cv2.VideoCapture(self.video_path)
            
            if not cap.isOpened():
                self.error_occurred.emit("Không thể mở video")
                return
            
            # Get video properties
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            # Setup video writer
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(self.output_path, fourcc, fps, (width, height))
            
            frame_num = 0
            all_detections = []
            unique_classes = set()
            total_inference_time = 0
            
            self.progress_updated.emit(0, "Bắt đầu xử lý video...")
            
            while self.running:
                ret, frame = cap.read()
                if not ret:
                    break
                
                frame_num += 1
                
                # Run detection
                detections, annotated, inference_time = self.detector.detect(
                    frame,
                    conf_threshold=self.conf_threshold,
                    iou_threshold=0.45
                )
                
                total_inference_time += inference_time
                
                # Track unique classes
                for det in detections:
                    unique_classes.add(det['class'])
                
                # Save detections
                all_detections.extend(detections)
                
                # Write annotated frame
                out.write(annotated)
                
                # Update progress
                progress = int((frame_num / total_frames) * 100)
                status = f"Frame {frame_num}/{total_frames} - {len(detections)} detections"
                self.progress_updated.emit(progress, status)
                self.frame_processed.emit(frame_num, total_frames, detections)
                
                # Log every 30 frames
                if frame_num % 30 == 0:
                    logger.info(f"Processed frame {frame_num}/{total_frames}")
            
            # Cleanup
            cap.release()
            out.release()
            
            # Emit results
            if self.running:  # Only if not cancelled
                results = {
                    'total_frames': total_frames,
                    'processed_frames': frame_num,
                    'total_detections': len(all_detections),
                    'unique_classes': list(unique_classes),
                    'avg_inference_time': total_inference_time / frame_num if frame_num > 0 else 0,
                    'fps': fps,
                    'resolution': f"{width}x{height}",
                    'output_path': self.output_path
                }
                self.processing_completed.emit(results)
            
            logger.info(f"Video processing completed: {frame_num} frames")
            
        except Exception as e:
            logger.error(f"Error processing video: {e}", exc_info=True)
            self.error_occurred.emit(str(e))
    
    def stop(self):
        """Stop processing"""
        self.running = False


# =====================================================
# BATCH IMAGE PROCESSING THREAD
# =====================================================

class BatchProcessThread(QThread):
    """Thread for processing multiple images"""
    
    # Signals
    progress_updated = pyqtSignal(int, str)  # progress %, status message
    image_processed = pyqtSignal(int, int, str, int)  # current, total, filename, detections_count
    processing_completed = pyqtSignal(dict)  # results dict
    error_occurred = pyqtSignal(str)
    
    def __init__(self, image_paths, detector, output_dir, conf_threshold=0.55, verifier=None):
        super().__init__()
        self.image_paths = image_paths
        self.detector = detector
        self.output_dir = Path(output_dir)
        self.conf_threshold = conf_threshold
        self.verifier = verifier
        self.running = True
        
    def run(self):
        """Process batch of images"""
        try:
            self.output_dir.mkdir(parents=True, exist_ok=True)
            
            total_images = len(self.image_paths)
            all_results = []
            total_detections = 0
            unique_classes = set()
            total_time = 0
            
            self.progress_updated.emit(0, "Bắt đầu xử lý batch...")
            
            for idx, img_path in enumerate(self.image_paths):
                if not self.running:
                    break
                
                try:
                    # Load image
                    img = cv2.imread(str(img_path))
                    if img is None:
                        logger.warning(f"Cannot read image: {img_path}")
                        continue
                    
                    # Run detection
                    start_time = time.time()
                    detections, annotated, inference_time = self.detector.detect(
                        img,
                        conf_threshold=self.conf_threshold,
                        iou_threshold=0.45
                    )
                    
                    # Verify with OCR if available
                    if self.verifier and detections:
                        detections = self.verifier.verify_batch(img, detections)
                    
                    process_time = (time.time() - start_time) * 1000
                    
                    # Save annotated image
                    filename = Path(img_path).stem
                    output_path = self.output_dir / f"{filename}_detected.jpg"
                    cv2.imwrite(str(output_path), annotated)
                    
                    # Track stats
                    total_detections += len(detections)
                    total_time += process_time
                    for det in detections:
                        unique_classes.add(det['class'])
                    
                    # Save result
                    all_results.append({
                        'filename': Path(img_path).name,
                        'detections_count': len(detections),
                        'detections': detections,
                        'time': process_time,
                        'output_path': str(output_path)
                    })
                    
                    # Update progress
                    progress = int(((idx + 1) / total_images) * 100)
                    status = f"Đã xử lý {idx + 1}/{total_images} ảnh"
                    self.progress_updated.emit(progress, status)
                    self.image_processed.emit(
                        idx + 1, 
                        total_images, 
                        Path(img_path).name, 
                        len(detections)
                    )
                    
                    logger.info(f"Processed {idx + 1}/{total_images}: {Path(img_path).name}")
                    
                except Exception as e:
                    logger.error(f"Error processing {img_path}: {e}")
                    continue
            
            # Emit results
            if self.running:
                results = {
                    'total_images': total_images,
                    'processed_images': len(all_results),
                    'total_detections': total_detections,
                    'unique_classes': list(unique_classes),
                    'avg_time': total_time / len(all_results) if all_results else 0,
                    'output_dir': str(self.output_dir),
                    'results': all_results
                }
                self.processing_completed.emit(results)
            
            logger.info(f"Batch processing completed: {len(all_results)} images")
            
        except Exception as e:
            logger.error(f"Error in batch processing: {e}", exc_info=True)
            self.error_occurred.emit(str(e))
    
    def stop(self):
        """Stop processing"""
        self.running = False


# =====================================================
# DEMO IMAGE CARD
# =====================================================

class DemoImageCard(QWidget):
    """Card for demo image selection"""
    
    clicked = pyqtSignal(str)  # Emit image path
    
    def __init__(self, image_path, parent=None):
        super().__init__(parent)
        self.image_path = str(image_path)
        self.setup_ui()
        self.apply_styles()
    
    def setup_ui(self):
        """Setup UI"""
        
        layout = QVBoxLayout()
        layout.setContentsMargins(Spacing.SM, Spacing.SM, Spacing.SM, Spacing.SM)
        layout.setSpacing(Spacing.XS)
        
        # Image thumbnail
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setFixedSize(120, 120)
        self.image_label.setStyleSheet(f"""
            QLabel {{
                border: 2px solid {Colors.BORDER};
                border-radius: 8px;
                background-color: {Colors.GRAY_100};
            }}
        """)
        
        # Load and display thumbnail
        pixmap = QPixmap(self.image_path)
        if not pixmap.isNull():
            scaled = pixmap.scaled(116, 116, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.image_label.setPixmap(scaled)
        
        # Filename label
        filename = Path(self.image_path).name
        name_label = QLabel(filename)
        name_label.setFont(Fonts.small())
        name_label.setAlignment(Qt.AlignCenter)
        name_label.setWordWrap(True)
        name_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        
        # Select button
        self.btn_select = QPushButton("✓ Chọn")
        self.btn_select.setMinimumHeight(30)
        self.btn_select.setStyleSheet(StyleSheets.button_primary(30))
        self.btn_select.clicked.connect(lambda: self.clicked.emit(self.image_path))
        
        layout.addWidget(self.image_label)
        layout.addWidget(name_label)
        layout.addWidget(self.btn_select)
        
        self.setLayout(layout)
    
    def apply_styles(self):
        """Apply styles"""
        self.setStyleSheet(f"""
            DemoImageCard {{
                background-color: {Colors.BG_SECONDARY};
                border: 2px solid {Colors.BORDER};
                border-radius: 8px;
            }}
            DemoImageCard:hover {{
                border: 2px solid {Colors.PRIMARY};
                background-color: {Colors.PRIMARY_BG};
            }}
        """)
        
        apply_shadow(self, blur=8, opacity=0.1)


# =====================================================
# MAIN UPLOAD TAB
# =====================================================

class UploadTab(QWidget):
    """
    Upload Tab - Upload and detect images/videos
    
    NEW FEATURES:
    - Video upload and processing
    - Better image display (full size inline)
    - Unique class tracking
    """
    
    # Signals
    detection_completed = pyqtSignal(dict)  # Emit detection results
    
    def __init__(self, detector, parent=None):
        """
        Initialize upload tab
        
        Args:
            detector: YOLODetector instance
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.detector = detector
        self.current_image = None
        self.current_result = None
        self.demo_images_path = Path('demo_images')
        self.video_thread = None
        self.batch_thread = None
        
        # Initialize OCR verifier if available
        if OCR_AVAILABLE:
            try:
                self.verifier = SpeedSignVerifier()
                logger.info("✅ OCR verification enabled")
            except Exception as e:
                self.verifier = None
                logger.warning(f"OCR verification disabled: {e}")
        else:
            self.verifier = None
            logger.info("ℹ️ OCR verification not available (install pytesseract)")
        
        self.setup_ui()
        self.load_demo_images()
    
    def setup_ui(self):
        """Setup UI"""
        
        # Main scroll area
        main_scroll = QScrollArea()
        main_scroll.setWidgetResizable(True)
        main_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        main_scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: transparent;
            }
        """)
        
        # Content widget
        content_widget = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(Spacing.MD, Spacing.MD, Spacing.MD, Spacing.MD)
        main_layout.setSpacing(Spacing.MD)
        
        # ========== HEADER ==========
        header = QLabel("UPLOAD ANH")
        header.setFont(Fonts.heading(Typography.SIZE_XL))
        header.setStyleSheet(StyleSheets.header_label())
        header.setAlignment(Qt.AlignCenter)
        
        # ========== MODE SELECTOR (Video mode hidden - use Batch Tools tab) ==========
        # Mode selector hidden - only Image mode
        mode_group = QWidget()  # Empty widget, no visible mode selector
        mode_group.setVisible(False)
        
        # Keep variables for backward compatibility
        self.btn_mode_image = QPushButton()
        self.btn_mode_video = QPushButton()
        
        # ========== IMAGE UPLOAD OPTIONS ==========
        self.image_upload_widget = QWidget()
        image_upload_layout = QVBoxLayout()
        image_upload_layout.setSpacing(Spacing.SM)
        
        # Demo images checkbox
        self.check_demo = QCheckBox("🎨 Dùng ảnh demo có sẵn")
        self.check_demo.setFont(Fonts.body())
        self.check_demo.setStyleSheet(StyleSheets.checkbox())
        self.check_demo.stateChanged.connect(self.toggle_demo_mode)
        
        # Demo images scroll area
        self.demo_scroll = QScrollArea()
        self.demo_scroll.setWidgetResizable(True)
        self.demo_scroll.setMaximumHeight(250)
        self.demo_scroll.setVisible(False)
        self.demo_scroll.setStyleSheet(f"""
            QScrollArea {{
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                background-color: {Colors.GRAY_50};
            }}
        """)
        
        self.demo_container = QWidget()
        self.demo_layout = QGridLayout()
        self.demo_layout.setSpacing(Spacing.SM)
        self.demo_container.setLayout(self.demo_layout)
        self.demo_scroll.setWidget(self.demo_container)
        
        # OR divider
        or_label = QLabel("────────────── HOẶC ──────────────")
        or_label.setAlignment(Qt.AlignCenter)
        or_label.setStyleSheet(f"""
            color: {Colors.TEXT_SECONDARY}; 
            font-weight: {Typography.WEIGHT_SEMIBOLD};
        """)
        
        # File upload buttons
        upload_buttons_layout = QHBoxLayout()
        upload_buttons_layout.setSpacing(Spacing.SM)
        
        self.btn_upload_image = QPushButton("🖼️ Chọn 1 ảnh")
        self.btn_upload_image.setMinimumHeight(50)
        self.btn_upload_image.setStyleSheet(StyleSheets.button_primary(50))
        self.btn_upload_image.clicked.connect(self.upload_image)
        
        self.btn_upload_batch = QPushButton("📁 Chọn nhiều ảnh (Batch)")
        self.btn_upload_batch.setMinimumHeight(50)
        self.btn_upload_batch.setStyleSheet(StyleSheets.button_secondary(50))
        self.btn_upload_batch.clicked.connect(self.upload_batch_images)
        
        upload_buttons_layout.addWidget(self.btn_upload_image)
        upload_buttons_layout.addWidget(self.btn_upload_batch)
        
        # Drag & drop hint
        hint_label = QLabel("💡 Tip: Bạn có thể kéo thả ảnh vào đây")
        hint_label.setAlignment(Qt.AlignCenter)
        hint_label.setFont(Fonts.small())
        hint_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-style: italic;")
        
        image_upload_layout.addWidget(self.check_demo)
        image_upload_layout.addWidget(self.demo_scroll)
        image_upload_layout.addWidget(or_label)
        image_upload_layout.addLayout(upload_buttons_layout)
        image_upload_layout.addWidget(hint_label)
        
        self.image_upload_widget.setLayout(image_upload_layout)
        
        # ========== VIDEO UPLOAD OPTIONS ==========
        self.video_upload_widget = QWidget()
        video_upload_layout = QVBoxLayout()
        video_upload_layout.setSpacing(Spacing.SM)
        
        # Video settings
        settings_layout = QHBoxLayout()
        settings_layout.setSpacing(Spacing.MD)
        
        conf_label = QLabel("🎯 Confidence:")
        conf_label.setFont(Fonts.body())
        self.video_conf_spin = QSpinBox()
        self.video_conf_spin.setRange(10, 95)
        self.video_conf_spin.setValue(40)
        self.video_conf_spin.setSuffix("%")
        self.video_conf_spin.setMinimumHeight(35)
        self.video_conf_spin.setStyleSheet(f"""
            QSpinBox {{
                padding: 6px;
                border: 2px solid {Colors.BORDER};
                border-radius: 6px;
                background-color: white;
            }}
        """)
        
        settings_layout.addWidget(conf_label)
        settings_layout.addWidget(self.video_conf_spin)
        settings_layout.addStretch()
        
        # Upload button
        self.btn_upload_video = QPushButton("🎬 Chọn video từ máy tính...")
        self.btn_upload_video.setMinimumHeight(50)
        self.btn_upload_video.setStyleSheet(StyleSheets.button_primary(50))
        self.btn_upload_video.clicked.connect(self.upload_video)
        
        # Supported formats
        formats_label = QLabel("📝 Hỗ trợ: MP4, AVI, MOV, MKV")
        formats_label.setAlignment(Qt.AlignCenter)
        formats_label.setFont(Fonts.small())
        formats_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        
        video_upload_layout.addLayout(settings_layout)
        video_upload_layout.addWidget(self.btn_upload_video)
        video_upload_layout.addWidget(formats_label)
        
        self.video_upload_widget.setLayout(video_upload_layout)
        self.video_upload_widget.setVisible(False)
        
        # Wrap both in a group
        upload_group = QGroupBox("📂 Tải file lên")
        upload_group.setStyleSheet(StyleSheets.groupbox())
        upload_group_layout = QVBoxLayout()
        upload_group_layout.addWidget(self.image_upload_widget)
        upload_group_layout.addWidget(self.video_upload_widget)
        upload_group.setLayout(upload_group_layout)
        
        # ========== RESULTS AREA ==========
        self.results_widget = QWidget()
        self.results_layout = QVBoxLayout()
        self.results_layout.setContentsMargins(0, 0, 0, 0)
        self.results_layout.setSpacing(Spacing.MD)
        self.results_widget.setLayout(self.results_layout)
        self.results_widget.setVisible(False)
        
        # Add to main
        main_layout.addWidget(header)
        main_layout.addWidget(mode_group)
        main_layout.addWidget(upload_group)
        main_layout.addWidget(self.results_widget)
        main_layout.addStretch()
        
        content_widget.setLayout(main_layout)
        main_scroll.setWidget(content_widget)
        
        # Final layout
        final_layout = QVBoxLayout()
        final_layout.setContentsMargins(0, 0, 0, 0)
        final_layout.addWidget(main_scroll)
        self.setLayout(final_layout)
        
        # Enable drag & drop
        self.setAcceptDrops(True)
    
    def switch_mode(self, mode):
        """Switch between image and video mode"""
        if mode == 'image':
            self.btn_mode_image.setChecked(True)
            self.btn_mode_image.setStyleSheet(StyleSheets.button_primary(45))
            self.btn_mode_video.setChecked(False)
            self.btn_mode_video.setStyleSheet(StyleSheets.button_secondary(45))
            
            self.image_upload_widget.setVisible(True)
            self.video_upload_widget.setVisible(False)
        else:
            self.btn_mode_video.setChecked(True)
            self.btn_mode_video.setStyleSheet(StyleSheets.button_primary(45))
            self.btn_mode_image.setChecked(False)
            self.btn_mode_image.setStyleSheet(StyleSheets.button_secondary(45))
            
            self.image_upload_widget.setVisible(False)
            self.video_upload_widget.setVisible(True)
        
        # Clear results
        self.results_widget.setVisible(False)
    
    def load_demo_images(self):
        """Load demo images from demo_images/ folder"""
        
        # Clear existing
        for i in reversed(range(self.demo_layout.count())):
            widget = self.demo_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        if not self.demo_images_path.exists():
            msg = QLabel("⚠️ Chưa có thư mục demo_images/\n\nTạo thư mục và đặt ảnh vào đó")
            msg.setAlignment(Qt.AlignCenter)
            msg.setStyleSheet(f"""
                color: {Colors.WARNING}; 
                font-weight: {Typography.WEIGHT_SEMIBOLD}; 
                padding: {Spacing.LG}px;
            """)
            self.demo_layout.addWidget(msg, 0, 0, 1, 4)
            return
        
        # Find images
        image_files = []
        for ext in ['*.jpg', '*.jpeg', '*.png', '*.bmp', '*.jfif', '*.webp']:
            image_files.extend(list(self.demo_images_path.glob(ext)))
        
        if not image_files:
            msg = QLabel("⚠️ Không có ảnh trong demo_images/\n\nThêm ảnh để sử dụng")
            msg.setAlignment(Qt.AlignCenter)
            msg.setStyleSheet(f"""
                color: {Colors.WARNING}; 
                font-weight: {Typography.WEIGHT_SEMIBOLD}; 
                padding: {Spacing.LG}px;
            """)
            self.demo_layout.addWidget(msg, 0, 0, 1, 4)
            return
        
        # Create cards in 4-column grid
        for idx, img_file in enumerate(image_files):
            card = DemoImageCard(img_file)
            card.clicked.connect(self.process_image)
            
            row = idx // 4
            col = idx % 4
            self.demo_layout.addWidget(card, row, col)
        
        logger.info(f"Loaded {len(image_files)} demo images")
    
    def toggle_demo_mode(self, state):
        """Toggle demo images visibility"""
        self.demo_scroll.setVisible(state == Qt.Checked)
    
    def upload_image(self):
        """Open file dialog to upload image"""
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn ảnh",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.jfif *.webp)"
        )
        
        if file_path:
            self.process_image(file_path)
    
    def upload_batch_images(self):
        """Open file dialog to upload multiple images"""
        
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Chọn nhiều ảnh",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.jfif *.webp)"
        )
        
        if file_paths:
            self.process_batch_images(file_paths)
    
    def upload_video(self):
        """Open file dialog to upload video"""
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn video",
            "",
            "Videos (*.mp4 *.avi *.mov *.mkv *.flv *.wmv)"
        )
        
        if file_path:
            self.process_video(file_path)
    
    def process_image(self, file_path):
        """
        Process uploaded image
        
        Args:
            file_path: Path to image file
        """
        try:
            # Load image
            img = cv2.imread(str(file_path))
            if img is None:
                QMessageBox.critical(self, "Lỗi", "Không thể đọc ảnh!")
                return
            
            self.current_image = img
            
            # Show loading
            self.btn_upload_image.setEnabled(False)
            self.btn_upload_image.setText("⏳ Đang xử lý...")
            
            # Run detection
            start_time = time.time()
            
            detections, annotated, inference_time = self.detector.detect(
                img,
                conf_threshold=0.55,
                iou_threshold=0.45
            )
            
            # Verify speed signs with OCR if available
            if self.verifier and detections:
                logger.info(f"🔍 Verifying {len(detections)} detections with OCR...")
                detections = self.verifier.verify_batch(img, detections)
                
                # Log verification results
                for det in detections:
                    if det.get('verification_method') == 'ocr_mismatch':
                        logger.warning(
                            f"⚠️ OCR Correction: {det['original_class']} → {det['corrected_class']} "
                            f"(OCR: {det['ocr_speed']} km/h)"
                        )
                    elif det.get('verification_method') == 'ocr_match':
                        logger.info(f"✅ OCR Verified: {det['class']}")
            
            total_time = (time.time() - start_time) * 1000
            
            self.current_result = annotated
            
            # Display results
            self.display_image_results(img, annotated, detections, total_time, file_path)
            
            # Emit signal
            self.detection_completed.emit({
                'source': 'upload',
                'type': 'image',
                'detections': detections,
                'image': annotated,
                'time': total_time
            })
            
            logger.info(f"Processed image: {file_path}, {len(detections)} detections")
        
        except Exception as e:
            logger.error(f"Error processing image: {e}", exc_info=True)
            QMessageBox.critical(self, "Lỗi", f"Lỗi xử lý ảnh:\n{str(e)}")
        
        finally:
            self.btn_upload_image.setEnabled(True)
            self.btn_upload_image.setText("🖼️ Chọn 1 ảnh")
    
    def process_batch_images(self, file_paths):
        """
        Process batch of images
        
        Args:
            file_paths: List of image file paths
        """
        try:
            if not file_paths:
                return
            
            # Check detector
            if not self.detector.model:
                QMessageBox.warning(self, "Cảnh báo", "Model chưa được load!")
                return
            
            # Generate output directory
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_dir = Path('processed_images') / f"batch_{timestamp}"
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Create and start thread
            self.batch_thread = BatchProcessThread(
                file_paths,
                self.detector,
                output_dir,
                conf_threshold=0.55,
                verifier=self.verifier  # Pass OCR verifier
            )
            
            # Connect signals
            self.batch_thread.progress_updated.connect(self.update_batch_progress)
            self.batch_thread.image_processed.connect(self.on_batch_image_processed)
            self.batch_thread.processing_completed.connect(self.on_batch_completed)
            self.batch_thread.error_occurred.connect(self.on_batch_error)
            
            # Start processing
            self.batch_thread.start()
            
            # Show progress UI
            self.show_batch_processing_ui(len(file_paths), output_dir)
            
            logger.info(f"Started batch processing: {len(file_paths)} images")
        
        except Exception as e:
            logger.error(f"Error starting batch processing: {e}", exc_info=True)
            QMessageBox.critical(self, "Lỗi", f"Lỗi xử lý batch:\n{str(e)}")
    
    def process_video(self, file_path):
        """
        Process uploaded video
        
        Args:
            file_path: Path to video file
        """
        try:
            # Check if detector is loaded
            if not self.detector.model:
                QMessageBox.warning(self, "Cảnh báo", "Model chưa được load!")
                return
            
            # Generate output path
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_dir = Path('processed_videos')
            output_dir.mkdir(exist_ok=True)
            output_path = str(output_dir / f"processed_{timestamp}.mp4")
            
            # Get confidence
            conf = self.video_conf_spin.value() / 100.0
            
            # Create and start thread
            self.video_thread = VideoProcessThread(
                file_path,
                self.detector,
                output_path,
                conf
            )
            
            # Connect signals
            self.video_thread.progress_updated.connect(self.update_video_progress)
            self.video_thread.frame_processed.connect(self.on_frame_processed)
            self.video_thread.processing_completed.connect(self.on_video_completed)
            self.video_thread.error_occurred.connect(self.on_video_error)
            
            # Start processing
            self.video_thread.start()
            
            # Show progress UI
            self.show_video_processing_ui(file_path)
            
            logger.info(f"Started video processing: {file_path}")
        
        except Exception as e:
            logger.error(f"Error starting video processing: {e}", exc_info=True)
            QMessageBox.critical(self, "Lỗi", f"Lỗi xử lý video:\n{str(e)}")
    
    def show_video_processing_ui(self, video_path):
        """Show video processing progress UI"""
        
        # Clear previous results
        for i in reversed(range(self.results_layout.count())):
            widget = self.results_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        # Title
        title = QLabel("🎬 ĐANG XỬ LÝ VIDEO")
        title.setFont(Fonts.heading(Typography.SIZE_LG))
        title.setStyleSheet(f"color: {Colors.PRIMARY}; padding: {Spacing.SM}px 0;")
        
        # Video info
        info = QLabel(f"📁 File: {Path(video_path).name}")
        info.setFont(Fonts.body())
        info.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        
        # Progress bar
        self.video_progress = QProgressBar()
        self.video_progress.setMinimum(0)
        self.video_progress.setMaximum(100)
        self.video_progress.setValue(0)
        self.video_progress.setMinimumHeight(30)
        self.video_progress.setStyleSheet(f"""
            QProgressBar {{
                border: 2px solid {Colors.BORDER};
                border-radius: 8px;
                text-align: center;
                background-color: {Colors.GRAY_100};
                font-weight: {Typography.WEIGHT_BOLD};
            }}
            QProgressBar::chunk {{
                background-color: {Colors.SUCCESS};
                border-radius: 6px;
            }}
        """)
        
        # Status label
        self.video_status_label = QLabel("Đang khởi tạo...")
        self.video_status_label.setFont(Fonts.body())
        self.video_status_label.setAlignment(Qt.AlignCenter)
        self.video_status_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        
        # Live detection log
        log_label = QLabel("📊 Detection Log:")
        log_label.setFont(Fonts.heading(Typography.SIZE_MD))
        
        self.video_log = QTextEdit()
        self.video_log.setReadOnly(True)
        self.video_log.setMaximumHeight(150)
        self.video_log.setStyleSheet(StyleSheets.text_edit())
        self.video_log.setFont(Fonts.mono(Typography.SIZE_SM))
        
        # Cancel button
        self.btn_cancel_video = QPushButton("⏹️ Hủy xử lý")
        self.btn_cancel_video.setMinimumHeight(40)
        self.btn_cancel_video.setStyleSheet(StyleSheets.button_danger(40))
        self.btn_cancel_video.clicked.connect(self.cancel_video_processing)
        
        # Add to layout
        self.results_layout.addWidget(title)
        self.results_layout.addWidget(info)
        self.results_layout.addWidget(self.video_progress)
        self.results_layout.addWidget(self.video_status_label)
        self.results_layout.addWidget(log_label)
        self.results_layout.addWidget(self.video_log)
        self.results_layout.addWidget(self.btn_cancel_video)
        
        self.results_widget.setVisible(True)
    
    def update_video_progress(self, progress, status):
        """Update video processing progress"""
        self.video_progress.setValue(progress)
        self.video_status_label.setText(status)
    
    def on_frame_processed(self, frame_num, total_frames, detections):
        """Handle frame processed event"""
        if detections:
            msg = f"[Frame {frame_num}] {len(detections)} detections: "
            classes = [d['class'] for d in detections]
            msg += ', '.join(set(classes))
            self.video_log.append(msg)
            
            # Auto scroll
            scrollbar = self.video_log.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())
    
    def on_video_completed(self, results):
        """Handle video processing completed"""
        self.video_thread = None
        
        # Display results
        self.display_video_results(results)
        
        logger.info(f"Video processing completed: {results}")
    
    def on_video_error(self, error_msg):
        """Handle video processing error"""
        QMessageBox.critical(self, "Lỗi", f"Lỗi xử lý video:\n{error_msg}")
        self.results_widget.setVisible(False)
        self.video_thread = None
        logger.error(f"Video processing error: {error_msg}")
    
    def cancel_video_processing(self):
        """Cancel video processing"""
        if self.video_thread:
            reply = QMessageBox.question(
                self,
                "Xác nhận",
                "Bạn có chắc muốn hủy xử lý video?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                self.video_thread.stop()
                self.video_thread.wait(3000)
                self.video_thread = None
                
                self.results_widget.setVisible(False)
                QMessageBox.information(self, "Thông báo", "Đã hủy xử lý video")
                logger.info("Video processing cancelled by user")
    
    def show_batch_processing_ui(self, total_images, output_dir):
        """Show batch processing progress UI"""
        
        # Clear previous results
        for i in reversed(range(self.results_layout.count())):
            widget = self.results_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        # Title
        title = QLabel("📁 ĐANG XỬ LÝ BATCH")
        title.setFont(Fonts.heading(Typography.SIZE_LG))
        title.setStyleSheet(f"color: {Colors.PRIMARY}; padding: {Spacing.SM}px 0;")
        
        # Info
        info = QLabel(f"📊 Tổng số ảnh: {total_images}")
        info.setFont(Fonts.body())
        info.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        
        output_info = QLabel(f"📂 Lưu tại: {output_dir}")
        output_info.setFont(Fonts.small())
        output_info.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        
        # Progress bar
        self.batch_progress = QProgressBar()
        self.batch_progress.setMinimum(0)
        self.batch_progress.setMaximum(100)
        self.batch_progress.setValue(0)
        self.batch_progress.setMinimumHeight(30)
        self.batch_progress.setStyleSheet(f"""
            QProgressBar {{
                border: 2px solid {Colors.BORDER};
                border-radius: 8px;
                text-align: center;
                background-color: {Colors.GRAY_100};
                font-weight: {Typography.WEIGHT_BOLD};
            }}
            QProgressBar::chunk {{
                background-color: {Colors.SUCCESS};
                border-radius: 6px;
            }}
        """)
        
        # Status label
        self.batch_status_label = QLabel("Đang khởi tạo...")
        self.batch_status_label.setFont(Fonts.body())
        self.batch_status_label.setAlignment(Qt.AlignCenter)
        self.batch_status_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        
        # Log
        log_label = QLabel("📊 Processing Log:")
        log_label.setFont(Fonts.heading(Typography.SIZE_MD))
        
        self.batch_log = QTextEdit()
        self.batch_log.setReadOnly(True)
        self.batch_log.setMaximumHeight(200)
        self.batch_log.setStyleSheet(StyleSheets.text_edit())
        self.batch_log.setFont(Fonts.mono(Typography.SIZE_SM))
        
        # Cancel button
        self.btn_cancel_batch = QPushButton("⏹️ Hủy xử lý")
        self.btn_cancel_batch.setMinimumHeight(40)
        self.btn_cancel_batch.setStyleSheet(StyleSheets.button_danger(40))
        self.btn_cancel_batch.clicked.connect(self.cancel_batch_processing)
        
        # Add to layout
        self.results_layout.addWidget(title)
        self.results_layout.addWidget(info)
        self.results_layout.addWidget(output_info)
        self.results_layout.addWidget(self.batch_progress)
        self.results_layout.addWidget(self.batch_status_label)
        self.results_layout.addWidget(log_label)
        self.results_layout.addWidget(self.batch_log)
        self.results_layout.addWidget(self.btn_cancel_batch)
        
        self.results_widget.setVisible(True)
    
    def update_batch_progress(self, progress, status):
        """Update batch processing progress"""
        self.batch_progress.setValue(progress)
        self.batch_status_label.setText(status)
    
    def on_batch_image_processed(self, current, total, filename, det_count):
        """Handle image processed event"""
        msg = f"[{current}/{total}] {filename}: {det_count} detections"
        self.batch_log.append(msg)
        
        # Auto scroll
        scrollbar = self.batch_log.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def on_batch_completed(self, results):
        """Handle batch processing completed"""
        self.batch_thread = None
        
        # Show completion message
        QMessageBox.information(
            self,
            "✅ Hoàn thành",
            f"Đã xử lý: {results['processed_images']}/{results['total_images']} ảnh\n"
            f"Tổng detections: {results['total_detections']}\n"
            f"Thời gian TB: {results['avg_time']:.1f}ms\n"
            f"Classes phát hiện: {len(results['unique_classes'])}\n\n"
            f"📂 Lưu tại:\n{results['output_dir']}"
        )
        
        # Update log
        self.batch_log.append("\n" + "="*50)
        self.batch_log.append("✅ HOÀN THÀNH!")
        self.batch_log.append(f"Processed: {results['processed_images']}/{results['total_images']}")
        self.batch_log.append(f"Total detections: {results['total_detections']}")
        self.batch_log.append(f"Unique classes: {', '.join(results['unique_classes'][:5])}...")
        self.batch_log.append(f"Output: {results['output_dir']}")
        
        # Enable buttons
        self.btn_cancel_batch.setText("✅ Đóng")
        self.btn_cancel_batch.setStyleSheet(StyleSheets.button_primary(40))
        self.btn_cancel_batch.clicked.disconnect()
        self.btn_cancel_batch.clicked.connect(lambda: self.results_widget.setVisible(False))
        
        logger.info(f"Batch processing completed: {results}")
    
    def on_batch_error(self, error_msg):
        """Handle batch processing error"""
        QMessageBox.critical(self, "Lỗi", f"Lỗi xử lý batch:\n{error_msg}")
        self.results_widget.setVisible(False)
        self.batch_thread = None
        logger.error(f"Batch processing error: {error_msg}")
    
    def cancel_batch_processing(self):
        """Cancel batch processing"""
        if self.batch_thread:
            reply = QMessageBox.question(
                self,
                "Xác nhận",
                "Bạn có chắc muốn hủy xử lý batch?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                self.batch_thread.stop()
                self.batch_thread.wait(3000)
                self.batch_thread = None
                
                self.results_widget.setVisible(False)
                QMessageBox.information(self, "Thông báo", "Đã hủy xử lý batch")
                logger.info("Batch processing cancelled by user")
    
    def display_image_results(self, original, annotated, detections, total_time, file_path):
        """Display image detection results - ENHANCED WITH FULL SIZE DISPLAY"""
        
        # Clear previous results
        for i in reversed(range(self.results_layout.count())):
            widget = self.results_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        # ========== HEADER ==========
        header = QLabel("✅ KẾT QUẢ NHẬN DẠNG")
        header.setFont(Fonts.heading(Typography.SIZE_XL))
        header.setStyleSheet(f"""
            color: {Colors.SUCCESS};
            padding: {Spacing.SM}px 0;
        """)
        header.setAlignment(Qt.AlignCenter)
        
        # File info
        file_info = QLabel(f"📁 {Path(file_path).name}")
        file_info.setFont(Fonts.body())
        file_info.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        file_info.setAlignment(Qt.AlignCenter)
        
        # ========== METRICS ==========
        metrics_row = MetricRow()
        
        det_card = DetectionCard()
        det_card.update_count(len(detections))
        
        inf_card = InferenceCard()
        inf_card.update_time(total_time)
        
        metrics_row.add_card(det_card)
        metrics_row.add_card(inf_card)
        metrics_row.add_stretch()
        
        # ========== IMAGES DISPLAY - FULL SIZE INLINE ==========
        
        # Original image
        original_group = self.create_full_image_display(
            original, "🖼️ Ảnh gốc", show_download=False
        )
        
        # Result image
        result_group = self.create_full_image_display(
            annotated, "✅ Kết quả nhận dạng", 
            show_download=True, time_ms=total_time
        )
        
        # ========== DETECTION DETAILS ==========
        if len(detections) > 0:
            details_label = QLabel("📊 CHI TIẾT DETECTION")
            details_label.setFont(Fonts.heading(Typography.SIZE_LG))
            details_label.setStyleSheet(f"""
                color: {Colors.TEXT_PRIMARY}; 
                padding: {Spacing.MD}px 0 {Spacing.SM}px 0;
            """)
            
            # Detection list
            detection_list = DetectionList()
            detection_list.setMaximumHeight(300)
            detection_list.add_detections(detections)
            
            # Unique classes summary
            unique_classes = list(set(d['class'] for d in detections))
            summary = QLabel(
                f"🎯 Phát hiện {len(detections)} biển báo thuộc {len(unique_classes)} loại khác nhau"
            )
            summary.setFont(Fonts.body())
            summary.setStyleSheet(f"""
                color: {Colors.TEXT_SECONDARY};
                background-color: {Colors.PRIMARY_BG};
                padding: {Spacing.SM}px {Spacing.MD}px;
                border-radius: 6px;
                border-left: 4px solid {Colors.PRIMARY};
            """)
        else:
            # No detection
            no_det_label = QLabel("⚠️ KHÔNG PHÁT HIỆN BIỂN BÁO")
            no_det_label.setAlignment(Qt.AlignCenter)
            no_det_label.setFont(Fonts.heading(Typography.SIZE_LG))
            no_det_label.setStyleSheet(f"""
                color: {Colors.WARNING};
                background-color: {Colors.WARNING_BG};
                padding: {Spacing.XL}px;
                border-radius: 8px;
                font-weight: {Typography.WEIGHT_BOLD};
                border: 2px solid {Colors.WARNING};
            """)
        
        # ========== ADD TO LAYOUT ==========
        self.results_layout.addWidget(header)
        self.results_layout.addWidget(file_info)
        self.results_layout.addWidget(metrics_row)
        self.results_layout.addWidget(original_group)
        self.results_layout.addWidget(result_group)
        
        if len(detections) > 0:
            self.results_layout.addWidget(details_label)
            self.results_layout.addWidget(summary)
            self.results_layout.addWidget(detection_list)
        else:
            self.results_layout.addWidget(no_det_label)
        
        # Show results
        self.results_widget.setVisible(True)
    
    def display_video_results(self, results):
        """Display video processing results"""
        
        # Clear previous
        for i in reversed(range(self.results_layout.count())):
            widget = self.results_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        # ========== HEADER ==========
        header = QLabel("✅ VIDEO ĐÃ XỬ LÝ XONG")
        header.setFont(Fonts.heading(Typography.SIZE_XL))
        header.setStyleSheet(f"""
            color: {Colors.SUCCESS};
            padding: {Spacing.SM}px 0;
        """)
        header.setAlignment(Qt.AlignCenter)
        
        # ========== STATISTICS ==========
        stats_group = QGroupBox("📊 Thống kê")
        stats_group.setStyleSheet(StyleSheets.groupbox())
        stats_layout = QVBoxLayout()
        stats_layout.setSpacing(Spacing.SM)
        
        stats_text = f"""
<table style="width: 100%; line-height: 1.8;">
<tr><td><b>⏱️ Tổng số frame:</b></td><td>{results['processed_frames']}/{results['total_frames']}</td></tr>
<tr><td><b>🎯 Tổng số detection:</b></td><td>{results['total_detections']}</td></tr>
<tr><td><b>📋 Loại biển báo:</b></td><td>{len(results['unique_classes'])} loại</td></tr>
<tr><td><b>⚡ Inference trung bình:</b></td><td>{results['avg_inference_time']:.1f}ms</td></tr>
<tr><td><b>🎬 FPS:</b></td><td>{results['fps']}</td></tr>
<tr><td><b>📐 Resolution:</b></td><td>{results['resolution']}</td></tr>
</table>
        """
        
        stats_label = QLabel(stats_text)
        stats_label.setFont(Fonts.body())
        stats_label.setWordWrap(True)
        stats_label.setStyleSheet(f"""
            QLabel {{
                background-color: {Colors.GRAY_50};
                padding: {Spacing.MD}px;
                border-radius: 8px;
                border: 1px solid {Colors.BORDER};
            }}
        """)
        
        stats_layout.addWidget(stats_label)
        stats_group.setLayout(stats_layout)
        
        # ========== UNIQUE CLASSES ==========
        if results['unique_classes']:
            classes_group = QGroupBox("🎯 Các loại biển báo phát hiện")
            classes_group.setStyleSheet(StyleSheets.groupbox())
            classes_layout = QVBoxLayout()
            
            classes_text = ""
            for idx, cls in enumerate(sorted(results['unique_classes']), 1):
                classes_text += f"{idx}. ✓ {cls}\n"
            
            classes_label = QLabel(classes_text)
            classes_label.setFont(Fonts.body())
            classes_label.setStyleSheet(f"""
                QLabel {{
                    background-color: {Colors.SUCCESS_BG};
                    padding: {Spacing.MD}px;
                    border-radius: 8px;
                    border-left: 4px solid {Colors.SUCCESS};
                    color: {Colors.TEXT_PRIMARY};
                }}
            """)
            classes_label.setWordWrap(True)
            
            classes_layout.addWidget(classes_label)
            classes_group.setLayout(classes_layout)
        
        # ========== OUTPUT FILE ==========
        output_group = QGroupBox("💾 File đầu ra")
        output_group.setStyleSheet(StyleSheets.groupbox())
        output_layout = QVBoxLayout()
        output_layout.setSpacing(Spacing.SM)
        
        path_label = QLabel(f"📁 {results['output_path']}")
        path_label.setFont(Fonts.mono(Typography.SIZE_SM))
        path_label.setWordWrap(True)
        path_label.setStyleSheet(f"""
            QLabel {{
                background-color: {Colors.GRAY_100};
                padding: {Spacing.SM}px;
                border-radius: 6px;
                color: {Colors.TEXT_SECONDARY};
            }}
        """)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(Spacing.SM)
        
        btn_open = QPushButton("📂 Mở thư mục")
        btn_open.setMinimumHeight(40)
        btn_open.setStyleSheet(StyleSheets.button_secondary(40))
        btn_open.clicked.connect(lambda: self.open_output_folder(results['output_path']))
        
        btn_play = QPushButton("▶️ Xem video")
        btn_play.setMinimumHeight(40)
        btn_play.setStyleSheet(StyleSheets.button_primary(40))
        btn_play.clicked.connect(lambda: self.play_video(results['output_path']))
        
        btn_layout.addWidget(btn_open)
        btn_layout.addWidget(btn_play)
        
        output_layout.addWidget(path_label)
        output_layout.addLayout(btn_layout)
        output_group.setLayout(output_layout)
        
        # ========== ADD TO LAYOUT ==========
        self.results_layout.addWidget(header)
        self.results_layout.addWidget(stats_group)
        
        if results['unique_classes']:
            self.results_layout.addWidget(classes_group)
        
        self.results_layout.addWidget(output_group)
        
        # Success message
        success_msg = QLabel("✅ Video đã được xử lý thành công!")
        success_msg.setAlignment(Qt.AlignCenter)
        success_msg.setFont(Fonts.heading(Typography.SIZE_MD))
        success_msg.setStyleSheet(f"""
            color: {Colors.SUCCESS};
            background-color: {Colors.SUCCESS_BG};
            padding: {Spacing.MD}px;
            border-radius: 8px;
            border: 2px solid {Colors.SUCCESS};
        """)
        self.results_layout.addWidget(success_msg)
        
        self.results_widget.setVisible(True)
    
    def create_full_image_display(self, image, title, show_download=False, time_ms=None):
        """Create FULL SIZE image display group - NO RESTRICTION"""
        
        group = QGroupBox(title)
        group.setStyleSheet(StyleSheets.groupbox())
        layout = QVBoxLayout()
        layout.setSpacing(Spacing.SM)
        
        # Image label - FULL SIZE, NO LIMIT
        image_label = QLabel()
        image_label.setAlignment(Qt.AlignCenter)
        # NO setMinimumSize or setMaximumSize - let it be natural size
        image_label.setStyleSheet(f"""
            QLabel {{
                background-color: {Colors.GRAY_100};
                border: 2px solid {Colors.BORDER};
                border-radius: 8px;
                padding: {Spacing.SM}px;
            }}
        """)
        
        # Convert and display at FULL resolution
        h, w = image.shape[:2]
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        qt_image = QImage(rgb.data, w, h, 3 * w, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)
        
        # Scale to max 900px width while keeping aspect ratio
        max_width = 900
        if w > max_width:
            scaled = pixmap.scaled(max_width, int(h * max_width / w), 
                                   Qt.KeepAspectRatio, Qt.SmoothTransformation)
        else:
            scaled = pixmap  # Keep original if smaller
        
        image_label.setPixmap(scaled)
        
        # Make clickable for full view
        image_label.mousePressEvent = lambda e: self.view_full_image(image, title)
        image_label.setCursor(Qt.PointingHandCursor)
        
        # Info label
        info_text = f"📐 {w}×{h}px"
        if time_ms is not None:
            info_text += f"  |  ⏱️ {time_ms:.1f}ms"
        
        info_label = QLabel(info_text)
        info_label.setAlignment(Qt.AlignCenter)
        info_label.setFont(Fonts.body())
        info_label.setStyleSheet(f"""
            color: {Colors.TEXT_SECONDARY};
            font-weight: {Typography.WEIGHT_SEMIBOLD};
        """)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(Spacing.SM)
        
        btn_view = QPushButton("🔍 Xem đầy đủ")
        btn_view.setMinimumHeight(35)
        btn_view.setStyleSheet(StyleSheets.button_secondary(35))
        btn_view.clicked.connect(lambda: self.view_full_image(image, title))
        btn_layout.addWidget(btn_view)
        
        if show_download:
            btn_download = QPushButton("📥 Tải xuống")
            btn_download.setMinimumHeight(35)
            btn_download.setStyleSheet(StyleSheets.button_success(35))
            btn_download.clicked.connect(lambda: self.download_image(image))
            btn_layout.addWidget(btn_download)
        
        # Hint
        hint = QLabel("💡 Click vào ảnh để xem full size")
        hint.setAlignment(Qt.AlignCenter)
        hint.setFont(Fonts.small())
        hint.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-style: italic;")
        
        layout.addWidget(image_label)
        layout.addWidget(info_label)
        layout.addLayout(btn_layout)
        layout.addWidget(hint)
        
        group.setLayout(layout)
        return group
    
    def view_full_image(self, image, title):
        """Open image viewer dialog"""
        viewer = ImageViewerDialog(image, title, self)
        viewer.exec_()
    
    def download_image(self, image):
        """Download result image"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        default_name = f"result_{timestamp}.jpg"
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Lưu ảnh kết quả",
            default_name,
            "Images (*.jpg *.jpeg *.png)"
        )
        
        if file_path:
            cv2.imwrite(file_path, image)
            QMessageBox.information(
                self,
                "Thành công",
                f"Đã lưu ảnh:\n{file_path}"
            )
            logger.info(f"Downloaded image: {file_path}")
    
    def open_output_folder(self, file_path):
        """Open output folder in file explorer"""
        import platform
        import subprocess
        
        folder_path = str(Path(file_path).parent)
        
        try:
            if platform.system() == 'Windows':
                os.startfile(folder_path)
            elif platform.system() == 'Darwin':  # macOS
                subprocess.Popen(['open', folder_path])
            else:  # Linux
                subprocess.Popen(['xdg-open', folder_path])
            
            logger.info(f"Opened folder: {folder_path}")
        except Exception as e:
            logger.error(f"Error opening folder: {e}")
            QMessageBox.warning(self, "Cảnh báo", f"Không thể mở thư mục:\n{str(e)}")
    
    def play_video(self, file_path):
        """Play video with default player"""
        import platform
        import subprocess
        
        try:
            if platform.system() == 'Windows':
                os.startfile(file_path)
            elif platform.system() == 'Darwin':  # macOS
                subprocess.Popen(['open', file_path])
            else:  # Linux
                subprocess.Popen(['xdg-open', file_path])
            
            logger.info(f"Playing video: {file_path}")
        except Exception as e:
            logger.error(f"Error playing video: {e}")
            QMessageBox.warning(self, "Cảnh báo", f"Không thể mở video:\n{str(e)}")
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """Accept drag events with files"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def dropEvent(self, event: QDropEvent):
        """Handle dropped files"""
        files = [u.toLocalFile() for u in event.mimeData().urls()]
        
        if files:
            file = files[0]
            ext = Path(file).suffix.lower()
            
            # Check if image
            if ext in ['.jpg', '.jpeg', '.png', '.bmp', '.jfif', '.webp']:
                # Switch to image mode
                self.switch_mode('image')
                self.process_image(file)
            
            # Check if video
            elif ext in ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv']:
                # Switch to video mode
                self.switch_mode('video')
                self.process_video(file)
            
            else:
                QMessageBox.warning(
                    self,
                    "Cảnh báo",
                    "Định dạng file không được hỗ trợ!\n\n"
                    "Ảnh: JPG, PNG, BMP, WEBP\n"
                    "Video: MP4, AVI, MOV, MKV"
                )
    
    def cleanup(self):
        """Cleanup when closing"""
        if self.video_thread and self.video_thread.isRunning():
            logger.info("Cleanup: stopping video processing")
            self.video_thread.stop()
            self.video_thread.wait(3000)


# =====================================================
# END OF FILE
# =====================================================