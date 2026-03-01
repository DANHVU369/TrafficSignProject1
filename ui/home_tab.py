"""
Home Tab - Clean & Professional Welcome Dashboard
Main landing page for Traffic Sign Detection App
Author: Vũ Công Danh - 96264 - CNT63CL
Instructor: TS. Nguyễn Hữu Tuân
"""

import logging
from datetime import datetime

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QScrollArea, QGridLayout, QGroupBox, QPushButton, QFrame
)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QPixmap

from ui.styles import Colors, Fonts, Typography, Spacing, StyleSheets
from ui.widgets.nav_card import NavigationCard, QuickActionCard
from ui.widgets.stat_card import StatCard, InfoCard, ActivityItem

logger = logging.getLogger(__name__)


class HomeTab(QWidget):
    """
    Home Tab - Clean Professional Dashboard
    
    Simplified Layout:
    ┌─────────────────────────────────────────┐
    │  TRAFFIC SIGN DETECTION SYSTEM          │
    │  Project Info (Clean, Centered)         │
    ├─────────────────────────────────────────┤
    │  [Model Info]    [System Status]        │
    ├─────────────────────────────────────────┤
    │  STATISTICS (4 cards)                   │
    ├─────────────────────────────────────────┤
    │  DETECTION MODES (4 clear buttons)      │
    ├─────────────────────────────────────────┤
    │  RECENT ACTIVITY                        │
    └─────────────────────────────────────────┘
    """
    
    # Signals
    navigate_to_tab = pyqtSignal(int)
    
    def __init__(self, detector, history_manager, parent=None):
        super().__init__(parent)
        
        self.detector = detector
        self.history_manager = history_manager
        
        # Auto-refresh timer
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self.refresh_stats)
        self.refresh_timer.start(10000)
        
        self.setup_ui()
        logger.info("HomeTab initialized with clean design")
        
    def setup_ui(self):
        """Setup clean UI"""
        
        # Main scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #F9FAFB;
            }
        """)
        
        # Content widget
        content = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(Spacing.LG, Spacing.LG, Spacing.LG, Spacing.LG)
        main_layout.setSpacing(Spacing.LG)
        
        # ========== CLEAN HEADER ==========
        header = self.create_clean_header()
        
        # ========== PROJECT INFO (CLEAN) ==========
        project_info = self.create_clean_project_info()
        
        # ========== INFO CARDS ==========
        info_row = self.create_info_cards()
        
        # ========== STATISTICS ==========
        stats_section = self.create_stats_section()
        
        # ========== DETECTION MODES (SIMPLIFIED) ==========
        modes_section = self.create_detection_modes()
        
        # ========== RECENT ACTIVITY ==========
        activity_section = self.create_activity_section()
        
        # ========== ASSEMBLE ==========
        main_layout.addWidget(header)
        main_layout.addWidget(project_info)
        main_layout.addLayout(info_row)
        main_layout.addWidget(stats_section)
        main_layout.addWidget(modes_section)
        main_layout.addWidget(activity_section)
        main_layout.addStretch()
        
        content.setLayout(main_layout)
        scroll.setWidget(content)
        
        # Set main layout
        wrapper = QVBoxLayout()
        wrapper.setContentsMargins(0, 0, 0, 0)
        wrapper.addWidget(scroll)
        self.setLayout(wrapper)
        
    def create_clean_header(self):
        """Create clean, simple header"""
        
        header_widget = QWidget()
        header_widget.setStyleSheet(f"""
            background-color: white;
            border-radius: 8px;
            padding: {Spacing.XL}px;
            border: 2px solid #E5E7EB;
        """)
        
        layout = QVBoxLayout()
        layout.setSpacing(Spacing.SM)
        
        # Simple title
        title = QLabel("TRAFFIC SIGN DETECTION SYSTEM")
        title.setFont(Fonts.heading(Typography.SIZE_2XL))
        title.setStyleSheet(f"""
            color: {Colors.TEXT_PRIMARY};
            font-weight: bold;
        """)
        title.setAlignment(Qt.AlignCenter)
        
        # Subtitle
        subtitle = QLabel("Hệ thống nhận dạng biển báo giao thông sử dụng YOLOv8")
        subtitle.setFont(Fonts.body())
        subtitle.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        subtitle.setAlignment(Qt.AlignCenter)
        
        # Version
        version = QLabel("Version 2.0.0 | Desktop Application")
        version.setFont(Fonts.small())
        version.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        version.setAlignment(Qt.AlignCenter)
        
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(version)
        
        header_widget.setLayout(layout)
        return header_widget
    
    def create_clean_project_info(self):
        """Create clean project info section - like old design but centered, no icons"""
        
        info_widget = QWidget()
        info_widget.setStyleSheet(f"""
            background-color: white;
            border-radius: 8px;
            padding: {Spacing.LG}px;
            border: 2px solid #3B82F6;
        """)
        
        layout = QVBoxLayout()
        layout.setSpacing(Spacing.SM)
        
        # Main title with icon
        title_label = QLabel(" BÀI TẬP LỚN: NHẬN DẠNG CÁC BIỂN BÁO GIAO THÔNG SỬ DỤNG MÔ HÌNH MẠNG YOLOv8")
        title_label.setFont(Fonts.heading(Typography.SIZE_MD))
        title_label.setStyleSheet(f"""
            color: {Colors.PRIMARY};
            font-weight: bold;
            padding: {Spacing.MD}px;
            background-color: white;
            border: 2px solid #3B82F6;
            border-radius: 6px;
        """)
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setWordWrap(True)
        
        # Info row with 2 columns
        info_layout = QHBoxLayout()
        info_layout.setSpacing(Spacing.LG)
        
        # Left column - Student info
        student_widget = QWidget()
        student_widget.setStyleSheet(f"""
            background-color: white;
            border: 2px solid #3B82F6;
            border-radius: 6px;
            padding: {Spacing.MD}px;
        """)
        student_layout = QVBoxLayout()
        student_layout.setSpacing(Spacing.XS)
        
        student_header = QLabel("Sinh viên thực hiện:")
        student_header.setFont(Fonts.small())
        student_header.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-weight: bold; border: none;")
        student_header.setAlignment(Qt.AlignCenter)
        
        student_name = QLabel("Vũ Công Danh")
        student_name.setFont(Fonts.heading(Typography.SIZE_MD))
        student_name.setStyleSheet(f"color: {Colors.PRIMARY}; font-weight: bold; border: none;")
        student_name.setAlignment(Qt.AlignCenter)
        
        student_details = QLabel("MSSV: 96264 | Lớp: CNT63CL")
        student_details.setFont(Fonts.small())
        student_details.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; border: none;")
        student_details.setAlignment(Qt.AlignCenter)
        
        student_layout.addWidget(student_header)
        student_layout.addWidget(student_name)
        student_layout.addWidget(student_details)
        student_widget.setLayout(student_layout)
        
        # Right column - Instructor info
        instructor_widget = QWidget()
        instructor_widget.setStyleSheet(f"""
            background-color: white;
            border: 2px solid #3B82F6;
            border-radius: 6px;
            padding: {Spacing.MD}px;
        """)
        instructor_layout = QVBoxLayout()
        instructor_layout.setSpacing(Spacing.XS)
        
        instructor_header = QLabel("Giảng viên hướng dẫn:")
        instructor_header.setFont(Fonts.small())
        instructor_header.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-weight: bold; border: none;")
        instructor_header.setAlignment(Qt.AlignCenter)
        
        instructor_name = QLabel("TS. Nguyễn Hữu Tuân")
        instructor_name.setFont(Fonts.heading(Typography.SIZE_MD))
        instructor_name.setStyleSheet(f"color: {Colors.SUCCESS}; font-weight: bold; border: none;")
        instructor_name.setAlignment(Qt.AlignCenter)
        
        instructor_dept = QLabel("Khoa Công nghệ Thông tin")
        instructor_dept.setFont(Fonts.small())
        instructor_dept.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; border: none;")
        instructor_dept.setAlignment(Qt.AlignCenter)
        
        instructor_layout.addWidget(instructor_header)
        instructor_layout.addWidget(instructor_name)
        instructor_layout.addWidget(instructor_dept)
        instructor_widget.setLayout(instructor_layout)
        
        # Add columns to row
        info_layout.addWidget(student_widget)
        info_layout.addWidget(instructor_widget)
        
        # Add all to main layout
        layout.addWidget(title_label)
        layout.addWidget(QLabel())  # Small spacer
        layout.addLayout(info_layout)
        
        info_widget.setLayout(layout)
        return info_widget
        
    def create_info_cards(self):
        """Create simple info cards"""
        
        layout = QHBoxLayout()
        layout.setSpacing(Spacing.MD)
        
        # Model Info Card
        model_info = InfoCard(
            title="Thông tin Model",
            content_lines=[
                ("Kiến trúc", "YOLOv8n"),
                ("Độ chính xác", "mAP50 = 99.34%"),
                ("Dataset", "GTSRB (43 classes)"),
                ("Trạng thái", "Sẵn sàng")
            ],
            icon=""
        )
        
        # System Status Card
        system_info = InfoCard(
            title="Trạng thái Hệ thống",
            content_lines=[
                ("Phiên bản", "2.0.0"),
                ("Platform", "Desktop - PyQt5"),
                ("Camera", "Khả dụng"),
                ("GPU", self.get_gpu_status())
            ],
            icon=""
        )
        
        layout.addWidget(model_info)
        layout.addWidget(system_info)
        
        return layout
    
    def get_gpu_status(self):
        """Get GPU status"""
        try:
            import torch
            if torch.cuda.is_available():
                return f"CUDA ({torch.cuda.get_device_name(0)[:20]})"
            else:
                return "CPU Mode"
        except:
            return "CPU Mode"
        
    def create_stats_section(self):
        """Create clean statistics section"""
        
        group = QGroupBox("THỐNG KÊ")
        group.setStyleSheet(f"""
            QGroupBox {{
                font-size: {Typography.SIZE_LG}px;
                font-weight: bold;
                color: {Colors.TEXT_PRIMARY};
                border: 2px solid #E5E7EB;
                border-radius: 8px;
                margin-top: 12px;
                padding-top: 16px;
                background-color: white;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 20px;
                padding: 0 8px;
                background-color: white;
            }}
        """)
        
        layout = QGridLayout()
        layout.setSpacing(Spacing.MD)
        
        # Get stats
        total_detections = self.get_total_detections()
        avg_confidence = self.get_avg_confidence()
        most_detected = self.get_most_detected_class()
        total_sessions = self.get_total_sessions()
        
        # Clean stat cards
        self.total_card = StatCard(
            icon="",
            value=str(total_detections),
            label="Tổng số phát hiện",
            color=Colors.PRIMARY
        )
        
        self.conf_card = StatCard(
            icon="",
            value=f"{avg_confidence:.1f}%",
            label="Độ tin cậy TB",
            color=Colors.SUCCESS
        )
        
        self.class_card = StatCard(
            icon="",
            value=most_detected,
            label="Biển phổ biến nhất",
            color=Colors.WARNING
        )
        
        self.session_card = StatCard(
            icon="",
            value=str(total_sessions),
            label="Số phiên làm việc",
            color=Colors.INFO
        )
        
        layout.addWidget(self.total_card, 0, 0)
        layout.addWidget(self.conf_card, 0, 1)
        layout.addWidget(self.class_card, 0, 2)
        layout.addWidget(self.session_card, 0, 3)
        
        group.setLayout(layout)
        return group
        
    def create_detection_modes(self):
        """Create clean detection modes section"""
        
        group = QGroupBox("MENU")
        group.setStyleSheet(f"""
            QGroupBox {{
                font-size: {Typography.SIZE_LG}px;
                font-weight: bold;
                color: {Colors.TEXT_PRIMARY};
                border: 2px solid #E5E7EB;
                border-radius: 8px;
                margin-top: 12px;
                padding-top: 16px;
                background-color: white;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 20px;
                padding: 0 8px;
                background-color: white;
            }}
        """)
        
        layout = QGridLayout()
        layout.setSpacing(Spacing.LG)
        
        # Clean mode buttons
        upload_btn = self.create_mode_button(
            "TẢI ẢNH LÊN",
            "Upload ảnh từ máy tính\nHỗ trợ JPG, PNG",
            "#4F46E5",
            1
        )
        
        snapshot_btn = self.create_mode_button(
            "CHỤP ẢNH",
            "Chụp ảnh 1 lần với camera\nLive preview",
            "#10B981",
            2
        )
        
        camera_btn = self.create_mode_button(
            "CAMERA TRỰC TIẾP",
            "Phát hiện real-time\nAuto-capture",
            "#F59E0B",
            3
        )
        
        stats_btn = self.create_mode_button(
            "THỐNG KÊ",
            "Xem thống kê và lịch sử\n43 loại biển báo",
            "#EF4444",
            4
        )
        
        layout.addWidget(upload_btn, 0, 0)
        layout.addWidget(snapshot_btn, 0, 1)
        layout.addWidget(camera_btn, 1, 0)
        layout.addWidget(stats_btn, 1, 1)
        
        group.setLayout(layout)
        return group
    
    def create_mode_button(self, title, description, color, tab_index):
        """Create a clean mode button"""
        
        btn = QPushButton()
        btn.setMinimumHeight(100)
        btn.setCursor(Qt.PointingHandCursor)
        
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: white;
                border: 2px solid {color};
                border-radius: 8px;
                padding: {Spacing.LG}px;
                text-align: left;
                font-size: {Typography.SIZE_MD}px;
                font-weight: bold;
                color: {color};
            }}
            QPushButton:hover {{
                background-color: {color};
                color: white;
                border: 2px solid {color};
            }}
            QPushButton:pressed {{
                background-color: {color};
                opacity: 0.8;
            }}
        """)
        
        # Create content
        content_layout = QVBoxLayout()
        content_layout.setSpacing(Spacing.XS)
        
        title_label = QLabel(title)
        title_label.setFont(Fonts.heading(Typography.SIZE_MD))
        title_label.setStyleSheet("background: transparent; border: none;")
        
        desc_label = QLabel(description)
        desc_label.setFont(Fonts.small())
        desc_label.setStyleSheet("background: transparent; border: none; opacity: 0.8;")
        desc_label.setWordWrap(True)
        
        content_layout.addWidget(title_label)
        content_layout.addWidget(desc_label)
        
        btn.setLayout(content_layout)
        btn.clicked.connect(lambda: self.navigate_to_tab.emit(tab_index))
        
        return btn
        
    def create_activity_section(self):
        """Create clean activity section"""
        
        group = QGroupBox("HOẠT ĐỘNG GẦN ĐÂY")
        group.setStyleSheet(f"""
            QGroupBox {{
                font-size: {Typography.SIZE_LG}px;
                font-weight: bold;
                color: {Colors.TEXT_PRIMARY};
                border: 2px solid #E5E7EB;
                border-radius: 8px;
                margin-top: 12px;
                padding-top: 16px;
                background-color: white;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 20px;
                padding: 0 8px;
                background-color: white;
            }}
        """)
        
        layout = QVBoxLayout()
        layout.setSpacing(Spacing.SM)
        
        # Get recent entries
        recent_entries = self.get_recent_activity(limit=5)
        
        if recent_entries:
            for entry in recent_entries:
                activity_item = self.create_activity_item(entry)
                layout.addWidget(activity_item)
        else:
            no_activity = QLabel(
                "Chưa có hoạt động nào\n\n"
                "Hãy bắt đầu bằng cách chọn một trong các chế độ phát hiện ở trên"
            )
            no_activity.setFont(Fonts.body())
            no_activity.setStyleSheet(f"""
                color: {Colors.TEXT_SECONDARY};
                padding: {Spacing.XL}px;
                background-color: #F9FAFB;
                border-radius: 8px;
            """)
            no_activity.setAlignment(Qt.AlignCenter)
            layout.addWidget(no_activity)
        
        # Action buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(Spacing.SM)
        
        refresh_btn = QPushButton("Làm mới")
        refresh_btn.setMinimumHeight(40)
        refresh_btn.setStyleSheet(StyleSheets.button_secondary(40))
        refresh_btn.clicked.connect(self.refresh_stats)
        
        clear_btn = QPushButton("Xóa lịch sử")
        clear_btn.setMinimumHeight(40)
        clear_btn.setStyleSheet(StyleSheets.button_danger(40))
        clear_btn.clicked.connect(self.clear_history)
        
        btn_layout.addWidget(refresh_btn)
        btn_layout.addWidget(clear_btn)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        
        group.setLayout(layout)
        return group
    
    def create_activity_item(self, entry):
        """Create simple activity item"""
        
        detections = entry.get('detections', [])
        num_detections = len(detections)
        source = entry.get('source', 'unknown')
        timestamp = entry.get('timestamp', '')
        
        # Format info
        if num_detections == 0:
            title = "Không phát hiện được"
        elif num_detections == 1:
            class_name = detections[0].get('class', 'Unknown')
            title = f"1 phát hiện: {class_name}"
        else:
            title = f"{num_detections} phát hiện"
        
        source_map = {
            'upload': 'Upload',
            'snapshot': 'Chụp ảnh',
            'camera': 'Camera trực tiếp'
        }
        subtitle = source_map.get(source, source)
        time_str = self.format_timestamp(timestamp)
        
        item = ActivityItem(
            thumbnail=None,
            title=title,
            subtitle=subtitle,
            timestamp=time_str
        )
        
        return item
        
    # ========================================================================
    # DATA METHODS
    # ========================================================================
    
    def get_total_detections(self):
        try:
            entries = self.history_manager.get_all()
            return sum(len(entry.get('detections', [])) for entry in entries)
        except:
            return 0
    
    def get_total_sessions(self):
        try:
            return len(self.history_manager.get_all())
        except:
            return 0
            
    def get_avg_confidence(self):
        try:
            entries = self.history_manager.get_all()
            all_confs = []
            for entry in entries:
                for det in entry.get('detections', []):
                    all_confs.append(det.get('confidence', 0))
            return (sum(all_confs) / len(all_confs) * 100) if all_confs else 0
        except:
            return 0
            
    def get_most_detected_class(self):
        try:
            entries = self.history_manager.get_all()
            class_counts = {}
            for entry in entries:
                for det in entry.get('detections', []):
                    class_name = det.get('class', 'Unknown')
                    class_counts[class_name] = class_counts.get(class_name, 0) + 1
            
            if class_counts:
                most_common = max(class_counts, key=class_counts.get)
                count = class_counts[most_common]
                return f"{most_common} ({count})"
            return "Chưa có dữ liệu"
        except:
            return "Chưa có dữ liệu"
            
    def get_recent_activity(self, limit=5):
        try:
            entries = self.history_manager.get_all()
            sorted_entries = sorted(
                entries, 
                key=lambda x: x.get('timestamp', ''), 
                reverse=True
            )
            return sorted_entries[:limit]
        except:
            return []
            
    def format_timestamp(self, timestamp_str):
        try:
            dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            now = datetime.now(dt.tzinfo)
            diff = now - dt
            seconds = diff.total_seconds()
            
            if seconds < 60:
                return "Vừa xong"
            elif seconds < 3600:
                mins = int(seconds / 60)
                return f"{mins} phút trước"
            elif seconds < 86400:
                hours = int(seconds / 3600)
                return f"{hours} giờ trước"
            else:
                days = int(seconds / 86400)
                return f"{days} ngày trước"
        except:
            return timestamp_str
    
    def clear_history(self):
        try:
            from PyQt5.QtWidgets import QMessageBox
            
            reply = QMessageBox.question(
                self,
                "Xóa lịch sử",
                "Bạn có chắc muốn xóa toàn bộ lịch sử?\nHành động này không thể hoàn tác!",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                self.history_manager.clear()
                self.refresh_stats()
                QMessageBox.information(self, "Thành công", "Đã xóa toàn bộ lịch sử!")
                logger.info("History cleared")
        except Exception as e:
            logger.error(f"Error clearing history: {e}")
            
    def refresh_stats(self):
        try:
            logger.info("Refreshing stats...")
            self.total_card.update_value(str(self.get_total_detections()))
            self.conf_card.update_value(f"{self.get_avg_confidence():.1f}%")
            self.class_card.update_value(self.get_most_detected_class())
            self.session_card.update_value(str(self.get_total_sessions()))
            logger.info("Stats refreshed")
        except Exception as e:
            logger.error(f"Error refreshing stats: {e}")
    
    def cleanup(self):
        try:
            self.refresh_timer.stop()
            logger.info("HomeTab cleaned up")
        except:
            pass


# =====================================================
# END OF FILE
# =====================================================