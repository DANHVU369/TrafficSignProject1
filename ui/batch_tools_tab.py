"""
Batch Tools Tab - Xử lý hàng loạt, Export YOLO, Xem Video
Tab mới theo yêu cầu giảng viên
"""

import logging
import os
from pathlib import Path
from datetime import datetime

import cv2
import numpy as np
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGroupBox, QScrollArea, QGridLayout, QFileDialog,
    QMessageBox, QProgressBar, QTextEdit, QTableWidget,
    QTableWidgetItem, QHeaderView, QTabWidget, QListWidget, QSlider
)
from PyQt5.QtCore import Qt, pyqtSignal, QThread
from PyQt5.QtGui import QFont

from ui.styles import Colors, StyleSheets, Fonts, Spacing, Typography
from ui.widgets.video_player import VideoPlayerWidget
from core.label_exporter import export_batch_labels, create_classes_file
from core.report_exporter import export_csv, generate_batch_summary

logger = logging.getLogger(__name__)


class BatchProcessThread(QThread):
    """Thread xử lý batch ảnh"""
    
    progress = pyqtSignal(int, int, str)
    image_processed = pyqtSignal(dict)
    completed = pyqtSignal(list)
    error = pyqtSignal(str)
    
    def __init__(self, image_paths, detector, confidence=0.55):
        super().__init__()
        self.image_paths = image_paths
        self.detector = detector
        self.confidence = confidence
        self.running = True
        
    def run(self):
        results = []
        total = len(self.image_paths)
        
        for i, path in enumerate(self.image_paths):
            if not self.running:
                break
                
            try:
                img = cv2.imread(str(path))
                if img is None:
                    continue
                
                h, w = img.shape[:2]
                detections, annotated, time_ms = self.detector.detect(
                    img, conf_threshold=self.confidence
                )
                
                result = {
                    'filename': Path(path).name,
                    'filepath': str(path),
                    'image_width': w,
                    'image_height': h,
                    'detections': detections,
                    'inference_time': time_ms,
                    'annotated': annotated
                }
                results.append(result)
                self.image_processed.emit(result)
                
            except Exception as e:
                logger.error(f"Lỗi xử lý {path}: {e}")
            
            self.progress.emit(i + 1, total, Path(path).name)
        
        self.completed.emit(results)
    
    def stop(self):
        self.running = False


class BatchToolsTab(QWidget):
    """Tab công cụ xử lý hàng loạt"""
    
    detection_completed = pyqtSignal(dict)
    
    def __init__(self, detector, parent=None):
        super().__init__(parent)
        self.detector = detector
        self.batch_results = []
        self.current_folder = None
        self.process_thread = None
        
        self.setup_ui()
    
    def setup_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setSpacing(Spacing.MD)
        main_layout.setContentsMargins(Spacing.LG, Spacing.LG, Spacing.LG, Spacing.LG)
        
        # Tiêu đề
        title = QLabel("Công Cụ Xử Lý Hàng Loạt")
        title.setFont(Fonts.heading(Typography.SIZE_2XL))
        title.setStyleSheet(f"color: {Colors.PRIMARY}; font-weight: bold;")
        main_layout.addWidget(title)
        
        # Tab widget
        self.tools_tabs = QTabWidget()
        self.tools_tabs.setStyleSheet(StyleSheets.tab_widget())
        
        # Tab 1: Xử lý thư mục
        batch_widget = self._create_batch_tab()
        self.tools_tabs.addTab(batch_widget, "Xử Lý Thư Mục")
        
        # Tab 2: Xem Video
        video_widget = self._create_video_tab()
        self.tools_tabs.addTab(video_widget, "Xem Video")
        
        main_layout.addWidget(self.tools_tabs)
        self.setLayout(main_layout)
    
    def _create_batch_tab(self):
        """Tao tab xu ly thu muc anh - Layout 70-30 voi preview"""
        from PyQt5.QtWidgets import QSplitter, QScrollArea, QListWidget, QListWidgetItem
        from PyQt5.QtGui import QPixmap, QPainter
        
        widget = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setSpacing(Spacing.SM)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # === TOP: Folder selection + Controls ===
        top_layout = QHBoxLayout()
        
        self.folder_path_label = QLabel("Chưa chọn thư mục")
        self.folder_path_label.setStyleSheet(f"""
            padding: 8px;
            background-color: {Colors.GRAY_100};
            border-radius: 6px;
            color: {Colors.TEXT_SECONDARY};
        """)
        
        self.select_folder_btn = QPushButton("Chọn Thư Mục")
        self.select_folder_btn.setMinimumHeight(35)
        self.select_folder_btn.setStyleSheet(StyleSheets.button_primary(35))
        self.select_folder_btn.clicked.connect(self.select_folder)
        
        self.start_batch_btn = QPushButton("Bắt Đầu")
        self.start_batch_btn.setMinimumHeight(35)
        self.start_batch_btn.setEnabled(False)
        self.start_batch_btn.setStyleSheet(StyleSheets.button_success(35))
        self.start_batch_btn.clicked.connect(self.start_batch_processing)
        
        self.stop_batch_btn = QPushButton("Dừng")
        self.stop_batch_btn.setMinimumHeight(35)
        self.stop_batch_btn.setEnabled(False)
        self.stop_batch_btn.setStyleSheet(StyleSheets.button_danger(35))
        self.stop_batch_btn.clicked.connect(self.stop_batch_processing)
        
        top_layout.addWidget(self.folder_path_label, stretch=1)
        top_layout.addWidget(self.select_folder_btn)
        top_layout.addWidget(self.start_batch_btn)
        top_layout.addWidget(self.stop_batch_btn)
        main_layout.addLayout(top_layout)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimumHeight(20)
        self.progress_bar.setStyleSheet(StyleSheets.progress_bar())
        main_layout.addWidget(self.progress_bar)
        
        # === HORIZONTAL SPLITTER: Preview (70%) | List (30%) ===
        splitter = QSplitter(Qt.Horizontal)
        
        # === LEFT: IMAGE PREVIEW (70%) ===
        preview_widget = QWidget()
        preview_layout = QVBoxLayout()
        preview_layout.setContentsMargins(0, 0, Spacing.SM, 0)
        
        # Image label
        self.batch_image_label = QLabel("Chọn thư mục và bắt đầu xử lý")
        self.batch_image_label.setAlignment(Qt.AlignCenter)
        self.batch_image_label.setMinimumSize(400, 300)
        self.batch_image_label.setMouseTracking(True)
        self.batch_image_label.setCursor(Qt.OpenHandCursor)
        self.batch_image_label.setStyleSheet(f"""
            QLabel {{
                background-color: {Colors.GRAY_900};
                color: {Colors.GRAY_400};
                border-radius: 8px;
                font-size: 14px;
            }}
        """)
        
        # Mouse events for pan/zoom
        self.batch_pan_offset_x = 0
        self.batch_pan_offset_y = 0
        self.batch_is_panning = False
        self.batch_last_mouse_pos = None
        self.batch_zoom_scale = 1.0
        self.batch_current_pixmap = None
        
        self.batch_image_label.mousePressEvent = self._on_batch_mouse_press
        self.batch_image_label.mouseMoveEvent = self._on_batch_mouse_move
        self.batch_image_label.mouseReleaseEvent = self._on_batch_mouse_release
        self.batch_image_label.wheelEvent = self._on_batch_wheel
        self.batch_image_label.mouseDoubleClickEvent = self._on_batch_double_click
        
        preview_layout.addWidget(self.batch_image_label, 1)
        
        # Navigation
        nav_layout = QHBoxLayout()
        
        self.prev_btn = QPushButton("< Trước")
        self.prev_btn.setEnabled(False)
        self.prev_btn.clicked.connect(self.prev_image)
        
        self.image_index_label = QLabel("0/0")
        self.image_index_label.setAlignment(Qt.AlignCenter)
        self.image_index_label.setMinimumWidth(80)
        
        self.next_btn = QPushButton("Tiếp >")
        self.next_btn.setEnabled(False)
        self.next_btn.clicked.connect(self.next_image)
        
        nav_layout.addStretch()
        nav_layout.addWidget(self.prev_btn)
        nav_layout.addWidget(self.image_index_label)
        nav_layout.addWidget(self.next_btn)
        nav_layout.addStretch()
        preview_layout.addLayout(nav_layout)
        
        preview_widget.setLayout(preview_layout)
        splitter.addWidget(preview_widget)
        
        # === RIGHT: RESULTS LIST (35%) với ScrollArea ===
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
            QScrollBar::handle:vertical:hover {{
                background-color: {Colors.PRIMARY};
            }}
        """)
        
        # Container widget for scroll content
        results_container = QWidget()
        results_layout = QVBoxLayout()
        results_layout.setContentsMargins(Spacing.SM, 0, 0, 0)
        results_layout.setSpacing(Spacing.SM)
        
        # === SECTION 0: CAU HINH ===
        config_group = QGroupBox("CAU HINH")
        config_group.setFont(Fonts.heading(Typography.SIZE_MD))
        config_group.setStyleSheet(f"""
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
        config_layout = QGridLayout()
        config_layout.setSpacing(Spacing.SM)
        
        # Confidence slider
        conf_label = QLabel("Confidence:")
        conf_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-size: 12px;")
        self.batch_conf_slider = QSlider(Qt.Horizontal)
        self.batch_conf_slider.setRange(10, 90)
        self.batch_conf_slider.setValue(40)
        self.batch_conf_slider.setStyleSheet(StyleSheets.slider())
        self.batch_conf_value = QLabel("0.40")
        self.batch_conf_value.setStyleSheet(f"color: {Colors.SUCCESS}; font-weight: bold; min-width: 35px;")
        self.batch_conf_slider.valueChanged.connect(
            lambda v: self.batch_conf_value.setText(f"{v/100:.2f}")
        )
        
        config_layout.addWidget(conf_label, 0, 0)
        config_layout.addWidget(self.batch_conf_slider, 0, 1)
        config_layout.addWidget(self.batch_conf_value, 0, 2)
        
        # IOU slider
        iou_label = QLabel("IOU:")
        iou_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-size: 12px;")
        self.batch_iou_slider = QSlider(Qt.Horizontal)
        self.batch_iou_slider.setRange(20, 80)
        self.batch_iou_slider.setValue(45)
        self.batch_iou_slider.setStyleSheet(StyleSheets.slider())
        self.batch_iou_value = QLabel("0.45")
        self.batch_iou_value.setStyleSheet(f"color: {Colors.SUCCESS}; font-weight: bold; min-width: 35px;")
        self.batch_iou_slider.valueChanged.connect(
            lambda v: self.batch_iou_value.setText(f"{v/100:.2f}")
        )
        
        config_layout.addWidget(iou_label, 1, 0)
        config_layout.addWidget(self.batch_iou_slider, 1, 1)
        config_layout.addWidget(self.batch_iou_value, 1, 2)
        
        config_group.setLayout(config_layout)
        results_layout.addWidget(config_group)
        
        # === SECTION 1: DANH SACH FILE ===
        files_group = QGroupBox("DANH SACH FILE")
        files_group.setFont(Fonts.heading(Typography.SIZE_MD))
        files_group.setStyleSheet(f"""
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
        files_layout = QVBoxLayout()
        
        self.image_list = QListWidget()
        self.image_list.setMinimumHeight(180)  # Tăng chiều cao
        self.image_list.setMaximumHeight(250)
        self.image_list.setStyleSheet(f"""
            QListWidget {{
                background-color: {Colors.GRAY_900};
                border: none;
                border-radius: 6px;
            }}
            QListWidget::item {{
                padding: 6px 8px;
                border-bottom: 1px solid {Colors.GRAY_700};
                font-size: 12px;
            }}
            QListWidget::item:selected {{
                background-color: {Colors.PRIMARY}30;
            }}
            QListWidget::item:hover {{
                background-color: {Colors.GRAY_700};
            }}
        """)
        self.image_list.itemClicked.connect(self.on_image_list_clicked)
        files_layout.addWidget(self.image_list)
        files_group.setLayout(files_layout)
        results_layout.addWidget(files_group)
        
        # === SECTION 2: CHI TIET ANH HIEN TAI ===
        detail_group = QGroupBox("CHI TIET ANH")
        detail_group.setFont(Fonts.heading(Typography.SIZE_MD))
        detail_group.setStyleSheet(f"""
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
        detail_layout = QVBoxLayout()
        
        self.detail_label = QLabel("Chon anh de xem chi tiet")
        self.detail_label.setFont(Fonts.body())
        self.detail_label.setWordWrap(True)
        self.detail_label.setMinimumHeight(80)
        self.detail_label.setStyleSheet(f"""
            padding: 8px;
            background-color: {Colors.GRAY_800};
            border-radius: 4px;
            color: {Colors.TEXT_SECONDARY};
            font-size: 12px;
        """)
        detail_layout.addWidget(self.detail_label)
        detail_group.setLayout(detail_layout)
        results_layout.addWidget(detail_group)
        
        # === SECTION 3: THONG KE BATCH ===
        stats_group = QGroupBox("THONG KE BATCH")
        stats_group.setFont(Fonts.heading(Typography.SIZE_MD))
        stats_group.setStyleSheet(f"""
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
        stats_layout = QVBoxLayout()
        
        # Summary label with scroll
        self.summary_label = QLabel("")
        self.summary_label.setFont(Fonts.mono())
        self.summary_label.setStyleSheet(f"""
            padding: 8px;
            background-color: {Colors.GRAY_900};
            border-radius: 4px;
            color: {Colors.SUCCESS};
            font-size: 11px;
        """)
        self.summary_label.setWordWrap(True)
        self.summary_label.setMinimumHeight(120)
        stats_layout.addWidget(self.summary_label)
        stats_group.setLayout(stats_layout)
        results_layout.addWidget(stats_group)
        
        # === SECTION 4: EXPORT BUTTONS ===
        export_group = QGroupBox("XUAT FILE")
        export_group.setFont(Fonts.heading(Typography.SIZE_MD))
        export_group.setStyleSheet(f"""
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
        export_layout = QHBoxLayout()
        
        self.export_csv_btn = QPushButton("CSV")
        self.export_csv_btn.setEnabled(False)
        self.export_csv_btn.setMinimumHeight(35)
        self.export_csv_btn.setStyleSheet(StyleSheets.button_primary(35))
        self.export_csv_btn.clicked.connect(self.export_results_csv)
        
        self.export_yolo_btn = QPushButton("YOLO")
        self.export_yolo_btn.setEnabled(False)
        self.export_yolo_btn.setMinimumHeight(35)
        self.export_yolo_btn.setStyleSheet(StyleSheets.button_success(35))
        self.export_yolo_btn.clicked.connect(self.export_yolo_labels)
        
        export_layout.addWidget(self.export_csv_btn)
        export_layout.addWidget(self.export_yolo_btn)
        export_group.setLayout(export_layout)
        results_layout.addWidget(export_group)
        
        # Stretch at bottom
        results_layout.addStretch()
        
        # Set layout to container and add to scroll
        results_container.setLayout(results_layout)
        results_scroll.setWidget(results_container)
        splitter.addWidget(results_scroll)
        
        # Set sizes: 70% preview, 30% results
        splitter.setSizes([700, 300])
        splitter.setStretchFactor(0, 7)
        splitter.setStretchFactor(1, 3)
        
        main_layout.addWidget(splitter, 1)
        
        # Current image index
        self.current_batch_index = 0
        
        widget.setLayout(main_layout)
        return widget
    
    def _create_video_tab(self):
        """Tao tab xem video - YouTube style layout"""
        from PyQt5.QtWidgets import QSplitter, QScrollArea, QGroupBox
        
        widget = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setSpacing(Spacing.SM)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # === HORIZONTAL SPLITTER: Video (70%) | Results (30%) ===
        splitter = QSplitter(Qt.Horizontal)
        
        # === LEFT: VIDEO PLAYER (70%) ===
        self.video_player = VideoPlayerWidget(self.detector)
        self.video_player.video_finished.connect(self.on_video_finished)
        self.video_player.realtime_update.connect(self.update_video_realtime)
        self.video_player.video_loaded.connect(self.on_video_loaded)
        splitter.addWidget(self.video_player)
        
        # === RIGHT: RESULTS PANEL (30%) ===
        results_widget = QWidget()
        results_layout = QVBoxLayout()
        results_layout.setContentsMargins(Spacing.SM, 0, 0, 0)
        results_layout.setSpacing(Spacing.SM)
        
        # Title
        results_title = QLabel("KET QUA VIDEO")
        results_title.setFont(Fonts.heading(Typography.SIZE_LG))
        results_title.setStyleSheet(f"""
            color: {Colors.PRIMARY};
            padding: 10px 0;
            border-bottom: 2px solid {Colors.PRIMARY};
        """)
        results_layout.addWidget(results_title)
        
        # Stats - scrollable
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"""
            QScrollArea {{
                border: none;
                background-color: transparent;
            }}
        """)
        
        stats_container = QWidget()
        stats_layout = QVBoxLayout()
        stats_layout.setContentsMargins(0, Spacing.SM, 0, 0)
        stats_layout.setSpacing(Spacing.SM)
        
        # === SECTION 0: CAU HINH VIDEO ===
        video_config_group = QGroupBox("CAU HINH")
        video_config_group.setFont(Fonts.heading(Typography.SIZE_MD))
        video_config_group.setStyleSheet(f"""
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
        video_config_layout = QGridLayout()
        video_config_layout.setSpacing(Spacing.SM)
        
        # Confidence slider for video
        v_conf_label = QLabel("Confidence:")
        v_conf_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-size: 11px;")
        self.video_conf_slider = QSlider(Qt.Horizontal)
        self.video_conf_slider.setRange(10, 90)
        self.video_conf_slider.setValue(35)
        self.video_conf_slider.setStyleSheet(StyleSheets.slider())
        self.video_conf_value = QLabel("0.35")
        self.video_conf_value.setStyleSheet(f"color: {Colors.SUCCESS}; font-weight: bold; min-width: 30px;")
        self.video_conf_slider.valueChanged.connect(self._on_video_conf_changed)
        
        video_config_layout.addWidget(v_conf_label, 0, 0)
        video_config_layout.addWidget(self.video_conf_slider, 0, 1)
        video_config_layout.addWidget(self.video_conf_value, 0, 2)
        
        # IOU slider for video
        v_iou_label = QLabel("IOU:")
        v_iou_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-size: 11px;")
        self.video_iou_slider = QSlider(Qt.Horizontal)
        self.video_iou_slider.setRange(20, 80)
        self.video_iou_slider.setValue(45)
        self.video_iou_slider.setStyleSheet(StyleSheets.slider())
        self.video_iou_value = QLabel("0.45")
        self.video_iou_value.setStyleSheet(f"color: {Colors.SUCCESS}; font-weight: bold; min-width: 30px;")
        self.video_iou_slider.valueChanged.connect(
            lambda v: self.video_iou_value.setText(f"{v/100:.2f}")
        )
        
        video_config_layout.addWidget(v_iou_label, 1, 0)
        video_config_layout.addWidget(self.video_iou_slider, 1, 1)
        video_config_layout.addWidget(self.video_iou_value, 1, 2)
        
        video_config_group.setLayout(video_config_layout)
        stats_layout.addWidget(video_config_group)
        
        # === SECTION 1: THONG KE TONG ===
        stats_group = QGroupBox("THONG KE VIDEO")
        stats_group.setFont(Fonts.heading(Typography.SIZE_MD))
        stats_group.setStyleSheet(f"""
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
        stats_group_layout = QVBoxLayout()
        self.video_stats_label = QLabel("Chua co du lieu\n\nMo video de bat dau...")
        self.video_stats_label.setFont(Fonts.mono())
        self.video_stats_label.setWordWrap(True)
        self.video_stats_label.setStyleSheet(f"""
            color: {Colors.SUCCESS};
            padding: 8px;
            background-color: {Colors.GRAY_900};
            border-radius: 4px;
            font-size: 11px;
        """)
        stats_group_layout.addWidget(self.video_stats_label)
        stats_group.setLayout(stats_group_layout)
        stats_layout.addWidget(stats_group)
        
        # === SECTION 2: DANH SACH BIEN UNIQUE ===
        signs_group = QGroupBox("DANH SACH BIEN UNIQUE")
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
        signs_group_layout = QVBoxLayout()
        self.video_signs_list = QListWidget()
        self.video_signs_list.setMinimumHeight(120)
        self.video_signs_list.setMaximumHeight(220)
        self.video_signs_list.setFont(Fonts.mono())
        self.video_signs_list.setStyleSheet(f"""
            QListWidget {{
                background-color: {Colors.GRAY_900};
                border: 1px solid {Colors.GRAY_600};
                border-radius: 6px;
                padding: 4px;
            }}
            QListWidget::item {{
                padding: 6px 10px;
                margin: 2px 0;
                border-radius: 4px;
                background-color: {Colors.GRAY_800};
                color: #00FF88;
                font-size: 12px;
                font-weight: bold;
            }}
            QListWidget::item:hover {{
                background-color: {Colors.PRIMARY}40;
                color: #FFFFFF;
            }}
            QListWidget::item:selected {{
                background-color: {Colors.PRIMARY};
                color: #FFFFFF;
            }}
        """)
        signs_group_layout.addWidget(self.video_signs_list)
        signs_group.setLayout(signs_group_layout)
        stats_layout.addWidget(signs_group)
        
        # === SECTION 3: EXPORT BUTTONS ===
        export_group = QGroupBox("XUAT FILE")
        export_group.setFont(Fonts.heading(Typography.SIZE_MD))
        export_group.setStyleSheet(f"""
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
        export_layout = QHBoxLayout()
        
        self.video_export_csv_btn = QPushButton("CSV")
        self.video_export_csv_btn.setEnabled(False)
        self.video_export_csv_btn.setMinimumHeight(35)
        self.video_export_csv_btn.setStyleSheet(StyleSheets.button_primary(35))
        self.video_export_csv_btn.clicked.connect(self.export_video_csv)
        
        self.video_export_yolo_btn = QPushButton("YOLO")
        self.video_export_yolo_btn.setEnabled(False)
        self.video_export_yolo_btn.setMinimumHeight(35)
        self.video_export_yolo_btn.setStyleSheet(StyleSheets.button_success(35))
        self.video_export_yolo_btn.clicked.connect(self.export_video_yolo)
        
        export_layout.addWidget(self.video_export_csv_btn)
        export_layout.addWidget(self.video_export_yolo_btn)
        export_group.setLayout(export_layout)
        stats_layout.addWidget(export_group)
        
        stats_layout.addStretch()
        
        stats_container.setLayout(stats_layout)
        scroll.setWidget(stats_container)
        results_layout.addWidget(scroll)
        
        results_widget.setLayout(results_layout)
        splitter.addWidget(results_widget)
        
        # Set sizes: 70% video, 30% results
        splitter.setSizes([700, 300])
        splitter.setStretchFactor(0, 7)
        splitter.setStretchFactor(1, 3)
        
        main_layout.addWidget(splitter)
        widget.setLayout(main_layout)
        return widget
    
    def _create_accuracy_tab(self):
        """Tạo tab tính độ chính xác"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(Spacing.MD)
        
        # Hướng dẫn
        instructions = QLabel(
            "Sử dụng công cụ này để tính độ chính xác sau khi kiểm tra kết quả.\n"
            "Đếm số True Positive, False Positive, False Negative từ kết quả."
        )
        instructions.setFont(Fonts.body())
        instructions.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; padding: 15px;")
        instructions.setWordWrap(True)
        layout.addWidget(instructions)
        
        # Nút mở dialog
        self.open_accuracy_btn = QPushButton("Mở Công Cụ Tính Độ Chính Xác")
        self.open_accuracy_btn.setMinimumHeight(50)
        self.open_accuracy_btn.setStyleSheet(StyleSheets.button_primary(50))
        self.open_accuracy_btn.clicked.connect(self.open_accuracy_dialog)
        layout.addWidget(self.open_accuracy_btn)
        
        # Hiển thị kết quả cuối
        self.last_accuracy_label = QLabel("")
        self.last_accuracy_label.setFont(Fonts.heading(Typography.SIZE_LG))
        self.last_accuracy_label.setAlignment(Qt.AlignCenter)
        self.last_accuracy_label.setStyleSheet(f"""
            padding: 20px;
            background-color: {Colors.SUCCESS}15;
            border-radius: 10px;
            color: {Colors.SUCCESS};
        """)
        layout.addWidget(self.last_accuracy_label)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    # ========== XỬ LÝ BATCH ==========
    
    def select_folder(self):
        """Chọn thư mục chứa ảnh"""
        folder = QFileDialog.getExistingDirectory(
            self, "Chọn Thư Mục Chứa Ảnh", ""
        )
        
        if folder:
            self.current_folder = Path(folder)
            
            # Đếm ảnh
            extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp', '*.webp', '*.ppm']
            image_files = []
            for ext in extensions:
                image_files.extend(self.current_folder.glob(ext))
            
            if image_files:
                self.folder_path_label.setText(f"{folder} ({len(image_files)} ảnh)")
                self.folder_path_label.setStyleSheet(f"""
                    padding: 10px;
                    background-color: {Colors.SUCCESS}15;
                    border-radius: 6px;
                    color: {Colors.SUCCESS};
                """)
                self.start_batch_btn.setEnabled(True)
                self.image_files = image_files
            else:
                QMessageBox.warning(self, "Cảnh Báo", "Thư mục không có ảnh nào!")
    
    def start_batch_processing(self):
        """Bat dau xu ly batch"""
        if not hasattr(self, 'image_files') or not self.image_files:
            return
        
        self.batch_results = []
        self.image_list.clear()  # Clear list UI
        self.current_batch_index = 0
        self.batch_zoom_scale = 1.0
        self.batch_pan_offset_x = 0
        self.batch_pan_offset_y = 0
        self.batch_image_label.setText("Dang xu ly...")
        self.detail_label.setText("Dang xu ly anh...")
        self.progress_bar.setValue(0)
        self.progress_bar.setMaximum(len(self.image_files))
        
        self.start_batch_btn.setEnabled(False)
        self.stop_batch_btn.setEnabled(True)
        self.export_csv_btn.setEnabled(False)
        self.export_yolo_btn.setEnabled(False)
        
        self.process_thread = BatchProcessThread(
            self.image_files, self.detector, confidence=0.55
        )
        self.process_thread.progress.connect(self.on_batch_progress)
        self.process_thread.image_processed.connect(self.on_image_processed)
        self.process_thread.completed.connect(self.on_batch_completed)
        self.process_thread.start()
    
    def stop_batch_processing(self):
        """Dừng xử lý batch"""
        if self.process_thread:
            self.process_thread.stop()
            self.start_batch_btn.setEnabled(True)
            self.stop_batch_btn.setEnabled(False)
    
    def on_batch_progress(self, current, total, filename):
        """Cap nhat tien trinh"""
        self.progress_bar.setValue(current)
        self.detail_label.setText(f"Dang xu ly: {filename}\n({current}/{total})")
    
    def on_image_processed(self, result):
        """Xu ly ket qua tung anh"""
        self.batch_results.append(result)
        
        # Update image list (new UI)
        self.update_image_list(result)
        
        # Enable navigation
        self.prev_btn.setEnabled(True)
        self.next_btn.setEnabled(True)
    
    def on_batch_completed(self, results):
        """Hoàn thành xử lý batch"""
        self.start_batch_btn.setEnabled(True)
        self.stop_batch_btn.setEnabled(False)
        self.export_csv_btn.setEnabled(True)
        self.export_yolo_btn.setEnabled(True)
        
        # Update detail label with FULL STATS
        self.detail_label.setText("HOAN THANH XU LY!")
        
        summary = generate_batch_summary(results)
        
        # Calculate additional stats
        all_confs = []
        class_counts = summary.get('class_distribution', {})
        for r in results:
            for det in r.get('detections', []):
                all_confs.append(det.get('confidence', 0))
        
        conf_min = min(all_confs) * 100 if all_confs else 0
        conf_max = max(all_confs) * 100 if all_confs else 0
        conf_avg = summary.get('avg_confidence', 0) * 100
        
        # Most common class
        most_common = ""
        if class_counts:
            sorted_classes = sorted(class_counts.items(), key=lambda x: x[1], reverse=True)
            if sorted_classes:
                most_common = f"{sorted_classes[0][0]} ({sorted_classes[0][1]} lan)"
        
        # Build detailed stats text
        stats_text = f"""THONG KE BATCH
{'=' * 30}
Tong anh xu ly:        {summary['total_images']}
Anh co bien bao:       {summary['images_with_detections']} ({summary['images_with_detections']*100//max(summary['total_images'],1)}%)
Anh khong co bien:     {summary['images_without_detections']}
{'=' * 30}
Tong detections:       {summary['total_detections']}
Trung binh/anh:        {summary['avg_detections_per_image']:.1f} bien
{'=' * 30}
Confidence TB:         {conf_avg:.1f}%
Confidence Min:        {conf_min:.1f}%
Confidence Max:        {conf_max:.1f}%
{'=' * 30}
So loai bien:          {summary['unique_classes']} loai
Bien pho bien nhat:    {most_common}
{'=' * 30}
Inference Time TB:     {summary['avg_inference_time_ms']:.1f}ms/anh
Tong thoi gian:        {summary['total_inference_time_ms']/1000:.2f}s
""" 
        self.summary_label.setText(stats_text)
        
        QMessageBox.information(
            self, "Hoàn Thành",
            f"Đã xử lý {len(results)} ảnh!\n"
            f"Tổng số biển báo phát hiện: {summary['total_detections']}"
        )
    
    def export_results_csv(self):
        """Xuất kết quả ra CSV"""
        if not self.batch_results:
            return
        
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Lưu File CSV",
            f"batch_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "CSV Files (*.csv)"
        )
        
        if filepath:
            if export_csv(self.batch_results, filepath):
                QMessageBox.information(self, "Thành Công", f"Đã xuất: {filepath}")
            else:
                QMessageBox.warning(self, "Lỗi", "Không thể xuất CSV!")
    
    def export_yolo_labels(self):
        """Xuất labels định dạng YOLO"""
        if not self.batch_results:
            return
        
        # Đường dẫn mặc định: test_result/yolo_output
        from core.config import APP_ROOT
        default_dir = APP_ROOT / "test_result" / "yolo_output"
        default_dir.mkdir(parents=True, exist_ok=True)
        
        # Cho phép user thay đổi nếu muốn
        folder = QFileDialog.getExistingDirectory(
            self, 
            "Chọn Thư Mục Lưu Labels (Mặc định: test_result/yolo_output)", 
            str(default_dir)  # Mở tại thư mục mặc định
        )
        
        # Nếu user cancel, KHONG xuat
        if not folder:
            return
        
        output_dir = Path(folder)
        labels_dir = output_dir / "labels"
        images_dir = output_dir / "images"
        
        # Tạo thư mục
        labels_dir.mkdir(parents=True, exist_ok=True)
        images_dir.mkdir(parents=True, exist_ok=True)
        
        # Export labels
        summary = export_batch_labels(self.batch_results, labels_dir)
        
        # Tạo classes.txt
        if self.detector and self.detector.class_names:
            create_classes_file(self.detector.class_names, output_dir / "classes.txt")
            
            # Tạo dataset.yaml cho training
            from core.label_exporter import create_data_yaml
            create_data_yaml(
                train_path="images",
                val_path="images", 
                class_names=self.detector.class_names,
                output_path=output_dir / "dataset.yaml"
            )
        
        QMessageBox.information(
            self, "Thanh Cong",
            f"Da xuat {summary['success']}/{summary['total']} labels!\n"
            f"Luu tai: {output_dir}"
        )
    
    # ========== VIDEO ==========
    
    def on_video_finished(self, summary):
        """Xử lý video hoàn thành"""
        total_frames = summary.get('total_frames', 0)
        raw_dets = summary.get('raw_detections', 0)
        unique_total = summary.get('unique_signs_total', 0)
        unique_by_class = summary.get('unique_signs_by_class', {})
        video_path = summary.get('video_path', 'N/A')
        
        # Tạo text kết quả
        result_text = f"Video: {Path(video_path).name if video_path else 'N/A'}\n"
        result_text += f"Tổng frames: {total_frames}\n"
        result_text += f"Detections raw: {raw_dets}\n"
        result_text += f"Biển unique (sau lọc trùng): {unique_total}\n\n"
        
        if unique_by_class:
            result_text += "CHI TIẾT:\n"
            sorted_signs = sorted(unique_by_class.items(), key=lambda x: x[1], reverse=True)
            for class_name, count in sorted_signs[:10]:  # Top 10
                result_text += f"  - {class_name}: {count}\n"
            
            if len(sorted_signs) > 10:
                result_text += f"  ... và {len(sorted_signs) - 10} loại khác"
        
        self.video_stats_label.setText(result_text)
        self.video_stats_label.setStyleSheet(f"""
            padding: 10px;
            background-color: {Colors.SUCCESS}15;
            border-radius: 6px;
            color: {Colors.SUCCESS};
        """)
        
    def on_video_loaded(self, filepath):
        """Khi video duoc load -> Clear ket qua cu"""
        self.video_stats_label.setText("Dang cho phat video...")
        self.video_stats_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        
    def update_video_realtime(self, data):
        """Cap nhat ket qua video realtime"""
        frame = data.get('frame', 0)
        total = data.get('total_frames', 0)
        raw = data.get('raw_detections', 0)
        unique = data.get('unique_total', 0)
        unique_by_class = data.get('unique_by_class', {})
        current_detections = data.get('current_detections', [])
        
        # Tao thong bao ngan gon
        msg = f"Frame: {frame}/{total} | Raw: {raw} | UNIQUE: {unique}\n"
        
        if current_detections:
            msg += f"Dang phat hien: {', '.join([d['class'] for d in current_detections])}\n"
        
        if unique_by_class:
            msg += "-" * 30 + "\n"
            # Sap xep theo so luong
            sorted_signs = sorted(unique_by_class.items(), key=lambda x: x[1], reverse=True)
            for cls, count in sorted_signs:
                msg += f"  {cls}: {count}\n"
        
        self.video_stats_label.setText(msg) 
        # Highlight neu co detection
        if unique > 0:
            self.video_stats_label.setStyleSheet(f"""
                padding: 10px;
                background-color: {Colors.PRIMARY}10;
                border-radius: 6px;
                color: {Colors.TEXT_PRIMARY};
            """)
    
    # ========== ACCURACY ==========
    
    def open_accuracy_dialog(self):
        """Mở dialog tính độ chính xác"""
        dialog = AccuracyDialog(self)
        if dialog.exec_():
            results = dialog.get_results()
            self.last_accuracy_label.setText(
                f"Precision: {results['precision']:.2%} | "
                f"Recall: {results['recall']:.2%} | "
                f"F1: {results['f1']:.2%}"
            )
    
    def cleanup(self):
        """Don dep tai nguyen"""
        if self.process_thread:
            self.process_thread.stop()
            self.process_thread.wait()
        
        if hasattr(self, 'video_player'):
            self.video_player.cleanup()
    
    # ========== BATCH IMAGE PREVIEW ==========
    
    def display_batch_image(self, index):
        """Hien thi anh tai index"""
        from PyQt5.QtGui import QPixmap, QPainter
        
        if not self.batch_results or index < 0 or index >= len(self.batch_results):
            return
        
        self.current_batch_index = index
        result = self.batch_results[index]
        
        # Load annotated image
        annotated = result.get('annotated')
        if annotated is None:
            return
        
        # Convert to QPixmap
        import cv2
        frame_rgb = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
        h, w, ch = frame_rgb.shape
        bytes_per_line = ch * w
        
        from PyQt5.QtGui import QImage
        qt_image = QImage(frame_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)
        
        self.batch_current_pixmap = pixmap
        
        # Display with zoom/pan
        self._refresh_batch_display()
        
        # Update navigation
        self.image_index_label.setText(f"{index + 1}/{len(self.batch_results)}")
        self.prev_btn.setEnabled(index > 0)
        self.next_btn.setEnabled(index < len(self.batch_results) - 1)
        
        # Update detail - SHOW CLASS NAMES CLEARLY
        detections = result.get('detections', [])
        detail_text = f"FILE: {result.get('filename', 'N/A')}\n"
        detail_text += f"Size: {result.get('image_width', 0)}x{result.get('image_height', 0)}\n"
        detail_text += f"Time: {result.get('inference_time', 0):.1f}ms\n"
        detail_text += "-" * 25 + "\n"
        
        if detections:
            detail_text += f"PHAT HIEN {len(detections)} BIEN:\n\n"
            for i, det in enumerate(detections[:8]):  # Top 8
                class_name = det.get('class', 'Unknown')
                conf = det.get('confidence', 0)
                detail_text += f"  {i+1}. {class_name}\n"
                detail_text += f"     ({conf*100:.1f}%)\n"
            if len(detections) > 8:
                detail_text += f"\n  ... va {len(detections) - 8} bien khac"
            
            # Green style for detections
            self.detail_label.setStyleSheet(f"""
                padding: 10px;
                background-color: {Colors.SUCCESS}15;
                border-radius: 6px;
                color: {Colors.SUCCESS};
                font-weight: bold;
            """)
        else:
            detail_text += "\nKHONG PHAT HIEN BIEN BAO"
            # Gray style for no detections
            self.detail_label.setStyleSheet(f"""
                padding: 10px;
                background-color: {Colors.GRAY_800};
                border-radius: 6px;
                color: {Colors.TEXT_SECONDARY};
            """)
        
        self.detail_label.setText(detail_text)
        
        # Highlight in list
        self.image_list.setCurrentRow(index)
    
    def _refresh_batch_display(self):
        """Refresh hien thi voi zoom/pan"""
        from PyQt5.QtGui import QPainter
        
        if self.batch_current_pixmap is None:
            return
        
        label_size = self.batch_image_label.size()
        
        target_w = int(label_size.width() * self.batch_zoom_scale)
        target_h = int(label_size.height() * self.batch_zoom_scale)
        
        scaled = self.batch_current_pixmap.scaled(
            target_w, target_h,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        
        from PyQt5.QtGui import QPixmap
        result = QPixmap(label_size)
        result.fill(Qt.black)
        
        painter = QPainter(result)
        x = (label_size.width() - scaled.width()) // 2 + self.batch_pan_offset_x
        y = (label_size.height() - scaled.height()) // 2 + self.batch_pan_offset_y
        painter.drawPixmap(x, y, scaled)
        painter.end()
        
        self.batch_image_label.setPixmap(result)
    
    def prev_image(self):
        """Xem anh truoc"""
        if self.current_batch_index > 0:
            self.display_batch_image(self.current_batch_index - 1)
    
    def next_image(self):
        """Xem anh tiep"""
        if self.current_batch_index < len(self.batch_results) - 1:
            self.display_batch_image(self.current_batch_index + 1)
    
    def on_image_list_clicked(self, item):
        """Khi click vao item trong list"""
        index = self.image_list.row(item)
        self.display_batch_image(index)
    
    def update_image_list(self, result):
        """Cap nhat list khi co anh moi"""
        from PyQt5.QtWidgets import QListWidgetItem
        
        filename = result.get('filename', 'Unknown')
        num_dets = len(result.get('detections', []))
        
        item_text = f"{filename} ({num_dets} bien)"
        item = QListWidgetItem(item_text)
        
        if num_dets > 0:
            item.setForeground(Qt.green)
        else:
            item.setForeground(Qt.gray)
        
        self.image_list.addItem(item)
        
        # Auto display first image
        if len(self.batch_results) == 1:
            self.display_batch_image(0)
    
    # === BATCH MOUSE EVENTS ===
    
    def _on_batch_mouse_press(self, event):
        if event.button() == Qt.LeftButton:
            self.batch_is_panning = True
            self.batch_last_mouse_pos = event.pos()
            self.batch_image_label.setCursor(Qt.ClosedHandCursor)
    
    def _on_batch_mouse_move(self, event):
        if self.batch_is_panning and self.batch_last_mouse_pos:
            delta = event.pos() - self.batch_last_mouse_pos
            self.batch_pan_offset_x += delta.x()
            self.batch_pan_offset_y += delta.y()
            self.batch_last_mouse_pos = event.pos()
            self._refresh_batch_display()
    
    def _on_batch_mouse_release(self, event):
        if event.button() == Qt.LeftButton:
            self.batch_is_panning = False
            self.batch_last_mouse_pos = None
            self.batch_image_label.setCursor(Qt.OpenHandCursor)
    
    def _on_batch_wheel(self, event):
        delta = event.angleDelta().y()
        if delta > 0:
            self.batch_zoom_scale = min(3.0, self.batch_zoom_scale + 0.1)
        else:
            self.batch_zoom_scale = max(0.5, self.batch_zoom_scale - 0.1)
        self._refresh_batch_display()
    
    def _on_batch_double_click(self, event):
        self.batch_zoom_scale = 1.0
        self.batch_pan_offset_x = 0
        self.batch_pan_offset_y = 0
        self._refresh_batch_display()
    
    # ========== VIDEO HANDLERS ==========
    
    def on_video_loaded(self, filepath):
        """Khi video duoc load -> Clear ket qua cu"""
        self.video_results = None
        self.video_stats_label.setText("Dang tai video...")
        if hasattr(self, 'video_signs_list'):
            self.video_signs_list.clear()
        self.video_export_csv_btn.setEnabled(False)
        self.video_export_yolo_btn.setEnabled(False)
    
    def on_video_finished(self, summary):
        """Xu ly khi video quet xong"""
        # Luu ket qua
        self.video_results = summary
        
        # Cap nhat thong ke
        total_frames = summary.get('total_frames', 0)
        raw_dets = summary.get('raw_detections', 0)
        unique_total = summary.get('unique_signs_total', 0)
        unique_by_class = summary.get('unique_signs_by_class', {})
        video_path = summary.get('video_path', 'N/A')
        
        stats_text = f"Video: {Path(video_path).name if video_path else 'N/A'}\n"
        stats_text += "=" * 25 + "\n"
        stats_text += f"Tong frames:     {total_frames}\n"
        stats_text += f"Raw detections:  {raw_dets}\n"
        stats_text += f"Bien unique:     {unique_total}\n"
        stats_text += "=" * 25 + "\n"
        stats_text += f"So loai bien:    {len(unique_by_class)}"
        
        self.video_stats_label.setText(stats_text)
        
        # Cap nhat danh sach bien unique
        if hasattr(self, 'video_signs_list'):
            self.video_signs_list.clear()
            for class_name, count in sorted(unique_by_class.items(), key=lambda x: -x[1]):
                self.video_signs_list.addItem(f"{class_name}: {count}")
        
        # Enable export buttons
        self.video_export_csv_btn.setEnabled(True)
        self.video_export_yolo_btn.setEnabled(True)
    
    def update_video_realtime(self, data):
        """Cap nhat ket qua video REALTIME - hien thi ngay khi phat hien bien"""
        frame_num = data.get('frame', 0)
        total_frames = data.get('total_frames', 0)
        raw_dets = data.get('raw_detections', 0)
        unique_total = data.get('unique_total', 0)
        unique_by_class = data.get('unique_by_class', {})
        
        # Thong ke chi tiet
        conf_avg = data.get('conf_avg', 0)
        conf_min = data.get('conf_min', 0)
        conf_max = data.get('conf_max', 0)
        detection_rate = data.get('detection_rate', 0)
        fps = data.get('fps', 30)
        elapsed = data.get('elapsed_time', 0)
        
        # Luu data de export sau
        self.video_results = {
            'video_path': getattr(self.video_player, 'video_path', 'N/A') if hasattr(self, 'video_player') else 'N/A',
            'total_frames': total_frames,
            'raw_detections': raw_dets,
            'unique_signs_total': unique_total,
            'unique_signs_by_class': unique_by_class,
            'conf_avg': conf_avg,
            'conf_min': conf_min,
            'conf_max': conf_max
        }
        
        # Tim bien pho bien nhat
        most_common = ""
        if unique_by_class:
            top = max(unique_by_class.items(), key=lambda x: x[1])
            most_common = f"{top[0]} ({top[1]})"
        
        # Cap nhat thong ke - CHI TIET NHU TAB ANH
        if hasattr(self, 'video_stats_label'):
            progress = f"{frame_num}/{total_frames}" if total_frames > 0 else "0/0"
            percent = int(frame_num / total_frames * 100) if total_frames > 0 else 0
            
            stats_text = f"THONG KE VIDEO\n"
            stats_text += "=" * 25 + "\n"
            stats_text += f"Frame:          {progress}\n"
            stats_text += f"Tien do:        {percent}%\n"
            stats_text += "=" * 25 + "\n"
            stats_text += f"Raw detections: {raw_dets}\n"
            stats_text += f"Bien unique:    {unique_total}\n"
            stats_text += f"So loai bien:   {len(unique_by_class)}\n"
            if most_common:
                stats_text += f"Pho bien nhat:  {most_common}\n"
            stats_text += "=" * 25 + "\n"
            stats_text += f"Confidence TB:  {conf_avg*100:.1f}%\n"
            stats_text += f"Confidence Min: {conf_min*100:.1f}%\n"
            stats_text += f"Confidence Max: {conf_max*100:.1f}%\n"
            stats_text += "=" * 25 + "\n"
            stats_text += f"Detection Rate: {detection_rate:.1f}/s\n"
            stats_text += f"FPS:            {fps}\n"
            stats_text += f"Thoi gian:      {elapsed:.1f}s"
            
            self.video_stats_label.setText(stats_text)
        
        # Cap nhat danh sach bien REALTIME
        if hasattr(self, 'video_signs_list') and unique_by_class:
            self.video_signs_list.clear()
            for class_name, count in sorted(unique_by_class.items(), key=lambda x: -x[1]):
                self.video_signs_list.addItem(f"{class_name}: {count}")
        
        # Enable export buttons khi co du lieu
        if unique_total > 0:
            if hasattr(self, 'video_export_csv_btn'):
                self.video_export_csv_btn.setEnabled(True)
            if hasattr(self, 'video_export_yolo_btn'):
                self.video_export_yolo_btn.setEnabled(True)
    
    def export_video_csv(self):
        """Xuat ket qua video ra CSV"""
        if not self.video_results:
            QMessageBox.warning(self, "Loi", "Chua co ket qua video!")
            return
        
        from core.config import APP_ROOT
        default_dir = APP_ROOT / "test_result" / "video_results"
        default_dir.mkdir(parents=True, exist_ok=True)
        
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Luu CSV",
            str(default_dir / "video_detections.csv"),
            "CSV Files (*.csv)"
        )
        
        if filepath:
            try:
                unique_by_class = self.video_results.get('unique_signs_by_class', {})
                
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write("Class,Count\n")
                    for class_name, count in sorted(unique_by_class.items(), key=lambda x: -x[1]):
                        f.write(f"{class_name},{count}\n")
                    
                    f.write("\n")
                    f.write("Summary\n")
                    f.write(f"Video,{self.video_results.get('video_path', 'N/A')}\n")
                    f.write(f"Total Frames,{self.video_results.get('total_frames', 0)}\n")
                    f.write(f"Raw Detections,{self.video_results.get('raw_detections', 0)}\n")
                    f.write(f"Unique Signs,{self.video_results.get('unique_signs_total', 0)}\n")
                
                QMessageBox.information(self, "Thanh Cong", f"Da xuat CSV!\nLuu tai: {filepath}")
            except Exception as e:
                QMessageBox.critical(self, "Loi", f"Loi xuat CSV: {e}")
    
    def export_video_yolo(self):
        """Xuat ket qua video sang dinh dang YOLO"""
        if not self.video_results:
            QMessageBox.warning(self, "Loi", "Chua co ket qua video!")
            return
        
        from core.config import APP_ROOT
        default_dir = APP_ROOT / "test_result" / "video_yolo_output"
        default_dir.mkdir(parents=True, exist_ok=True)
        
        folder = QFileDialog.getExistingDirectory(
            self,
            "Chon Thu Muc Luu (Mac dinh: test_result/video_yolo_output)",
            str(default_dir)
        )
        
        # Nếu user cancel, KHONG xuat
        if not folder:
            return
        
        output_dir = Path(folder)
        
        try:
            # Tao classes.txt tu danh sach bien da phat hien
            unique_by_class = self.video_results.get('unique_signs_by_class', {})
            classes_file = output_dir / "classes.txt"
            
            with open(classes_file, 'w', encoding='utf-8') as f:
                for class_name in sorted(unique_by_class.keys()):
                    f.write(f"{class_name}\n")
            
            # Tao summary.txt
            summary_file = output_dir / "video_summary.txt"
            with open(summary_file, 'w', encoding='utf-8') as f:
                f.write(f"Video: {self.video_results.get('video_path', 'N/A')}\n")
                f.write(f"Total Frames: {self.video_results.get('total_frames', 0)}\n")
                f.write(f"Raw Detections: {self.video_results.get('raw_detections', 0)}\n")
                f.write(f"Unique Signs: {self.video_results.get('unique_signs_total', 0)}\n")
                f.write("\nDetections by class:\n")
                for class_name, count in sorted(unique_by_class.items(), key=lambda x: -x[1]):
                    f.write(f"  {class_name}: {count}\n")
            
            QMessageBox.information(
                self, "Thanh Cong",
                f"Da xuat ket qua video!\nLuu tai: {output_dir}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Loi", f"Loi xuat: {e}")
    
    def _on_video_conf_changed(self, value):
        """Khi slider confidence video thay doi"""
        conf = value / 100
        self.video_conf_value.setText(f"{conf:.2f}")
        
        # Cap nhat video player neu dang phat
        if hasattr(self, 'video_player') and self.video_player:
            self.video_player.set_confidence(conf)
