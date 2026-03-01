"""
History Card Widget - Card hiển thị 1 history item
Features: Thumbnail, info, actions (view, delete)
"""

from PyQt5.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QWidget, QMessageBox
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap, QCursor
import cv2
import os
from datetime import datetime
import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from ui.styles import Colors, StyleSheets, Fonts, apply_shadow


class HistoryCard(QFrame):
    """
    Card hiển thị 1 history entry
    
    Layout:
    ┌─────────────────┐
    │   [THUMBNAIL]   │  ← 180×180 clickable
    │   (200×200 bg)  │
    ├─────────────────┤
    │ ℹ️ 3 detections │  ← Info row
    │ 📸 Camera       │  ← Source badge
    │ 14:30:52        │  ← Timestamp
    ├─────────────────┤
    │ [👁️ View] [🗑️]  │  ← Action buttons
    └─────────────────┘
    """
    
    # Signals
    view_clicked = pyqtSignal(dict)    # Emit entry dict
    delete_clicked = pyqtSignal(dict)  # Emit entry dict
    
    def __init__(self, entry, parent=None):
        """
        Initialize history card
        
        Args:
            entry: History entry dict from HistoryManager
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.entry = entry
        self.setup_ui()
        self.apply_styles()
    
    def setup_ui(self):
        """Setup UI"""
        
        layout = QVBoxLayout()
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)
        
        # ========== THUMBNAIL (Compact) ==========
        self.thumbnail_label = QLabel()
        self.thumbnail_label.setAlignment(Qt.AlignCenter)
        self.thumbnail_label.setFixedSize(150, 150)
        self.thumbnail_label.setStyleSheet(f"""
            QLabel {{
                background-color: {Colors.BG_DARK};
                border: 2px solid {Colors.DARK_LIGHT};
                border-radius: 8px;
            }}
        """)

        self.thumbnail_label.mousePressEvent = lambda e: self.view_clicked.emit(self.entry)
        
        # Load thumbnail
        self.load_thumbnail()
        
        # ========== INFO SECTION ==========
        info_widget = QWidget()
        info_layout = QVBoxLayout()
        info_layout.setContentsMargins(5, 5, 5, 5)
        info_layout.setSpacing(4)
        
        # Detections count
        det_count = self.entry.get('num_detections', 0)
        self.det_label = QLabel(f"ℹ️ {det_count} detection{'s' if det_count != 1 else ''}")
        self.det_label.setFont(Fonts.body(size=11, bold=True))
        self.det_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY};")
        
        # Source badge
        source = self.entry.get('source', 'unknown')
        source_icon = self.get_source_icon(source)
        source_color = self.get_source_color(source)
        
        self.source_label = QLabel(f"{source_icon} {source.capitalize()}")
        self.source_label.setFont(Fonts.body(size=10))
        self.source_label.setStyleSheet(f"""
            QLabel {{
                color: white;
                background-color: {source_color};
                padding: 3px 8px;
                border-radius: 10px;
            }}
        """)
        
        # Timestamp
        timestamp_str = self.entry.get('timestamp', '')
        try:
            dt = datetime.fromisoformat(timestamp_str)
            time_str = dt.strftime('%H:%M:%S')
            date_str = dt.strftime('%d/%m/%Y')
        except:
            time_str = "Unknown"
            date_str = ""
        
        self.time_label = QLabel(f"🕐 {time_str}")
        self.time_label.setFont(Fonts.body(size=10))
        self.time_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        
        if date_str:
            self.date_label = QLabel(date_str)
            self.date_label.setFont(Fonts.body(size=9))
            self.date_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
            self.date_label.setAlignment(Qt.AlignCenter)
        
        info_layout.addWidget(self.det_label)
        info_layout.addWidget(self.source_label)
        info_layout.addWidget(self.time_label)
        if date_str:
            info_layout.addWidget(self.date_label)
        
        info_widget.setLayout(info_layout)
        
        # ========== ACTIONS ==========
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(5)
        
        self.btn_view = QPushButton("👁️ View")
        self.btn_view.setMinimumHeight(32)
        self.btn_view.setStyleSheet(StyleSheets.button_info(32))
        self.btn_view.clicked.connect(lambda: self.view_clicked.emit(self.entry))
        
        self.btn_delete = QPushButton("🗑️")
        self.btn_delete.setFixedSize(40, 32)
        self.btn_delete.setStyleSheet(StyleSheets.button_danger(32))
        self.btn_delete.clicked.connect(self.confirm_delete)
        self.btn_delete.setToolTip("Delete this entry")
        
        actions_layout.addWidget(self.btn_view)
        actions_layout.addWidget(self.btn_delete)
        
        # Add to main layout
        layout.addWidget(self.thumbnail_label)
        layout.addWidget(info_widget)
        layout.addLayout(actions_layout)
        
        self.setLayout(layout)
    
    def load_thumbnail(self):
        """Load and display thumbnail"""
        
        thumbnail_path = self.entry.get('thumbnail_path', '')
        
        if thumbnail_path and os.path.exists(thumbnail_path):
            # Load thumbnail
            pixmap = QPixmap(thumbnail_path)
            
            if not pixmap.isNull():
                # Scale to fit 150x150
                scaled = pixmap.scaled(
                    150, 150,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
                self.thumbnail_label.setPixmap(scaled)
            else:
                # Fallback
                self.show_placeholder()
        else:
            # Try loading from image_path
            image_path = self.entry.get('image_path', '')
            if image_path and os.path.exists(image_path):
                pixmap = QPixmap(image_path)
                if not pixmap.isNull():
                    scaled = pixmap.scaled(
                        150, 150,
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation
                    )
                    self.thumbnail_label.setPixmap(scaled)
                else:
                    self.show_placeholder()
            else:
                self.show_placeholder()
    
    def show_placeholder(self):
        """Show placeholder when image not available"""
        
        self.thumbnail_label.setText("📷\nNo Image")
        self.thumbnail_label.setFont(Fonts.header(size=16))
        self.thumbnail_label.setStyleSheet(f"""
            QLabel {{
                background-color: {Colors.GRAY};
                color: {Colors.TEXT_WHITE};
                border: 2px solid {Colors.GRAY_LIGHT};
                border-radius: 8px;
            }}
        """)
    
    def get_source_icon(self, source):
        """Get icon for source type"""
        
        icons = {
            'camera': '📹',
            'upload': '📤',
            'snapshot': '📸',
            'webcam': '📹'
        }
        return icons.get(source.lower(), '❓')
    
    def get_source_color(self, source):
        """Get color for source type"""
        
        colors = {
            'camera': Colors.PRIMARY_START,
            'upload': Colors.INFO,
            'snapshot': Colors.WARNING,
            'webcam': Colors.PRIMARY_START
        }
        return colors.get(source.lower(), Colors.GRAY)
    
    def confirm_delete(self):
        """Confirm before deleting"""
        
        reply = QMessageBox.question(
            self,
            "Xác nhận xóa",
            "Bạn có chắc muốn xóa entry này?\n\n"
            "Hành động này không thể hoàn tác.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.delete_clicked.emit(self.entry)
    
    def apply_styles(self):
        """Apply card styles"""
        
        self.setStyleSheet(f"""
            HistoryCard {{
                background-color: {Colors.WHITE};
                border: 2px solid {Colors.LIGHT};
                border-radius: 10px;
            }}
            HistoryCard:hover {{
                border: 2px solid {Colors.PRIMARY_START};
                background-color: {Colors.BG_PRIMARY};
            }}
        """)
        
        self.setFixedWidth(170)  # Reduced from 200 to fit 6 columns
        apply_shadow(self, blur=8, opacity=0.1)


class EmptyHistoryWidget(QWidget):
    """
    Widget hiển thị khi history trống
    
    ┌────────────────────────────┐
    │                            │
    │    📭                      │
    │    Chưa có lịch sử         │
    │                            │
    │    Bắt đầu nhận dạng để    │
    │    xem lịch sử tại đây!    │
    │                            │
    └────────────────────────────┘
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup UI"""
        
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(15)
        
        # Icon
        icon_label = QLabel("📭")
        icon_label.setFont(Fonts.header(size=64))
        icon_label.setAlignment(Qt.AlignCenter)
        
        # Title
        title_label = QLabel("Chưa có lịch sử")
        title_label.setFont(Fonts.header(size=20, bold=True))
        title_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY};")
        title_label.setAlignment(Qt.AlignCenter)
        
        # Message
        msg_label = QLabel(
            "Bắt đầu nhận dạng để xem lịch sử tại đây!\n\n"
            "💡 Sử dụng Upload, Snapshot, hoặc Webcam\n"
            "để tạo entries mới."
        )
        msg_label.setFont(Fonts.body(size=13))
        msg_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        msg_label.setAlignment(Qt.AlignCenter)
        msg_label.setWordWrap(True)
        
        layout.addWidget(icon_label)
        layout.addWidget(title_label)
        layout.addWidget(msg_label)
        
        self.setLayout(layout)
        self.setMinimumHeight(400)


class LoadingHistoryWidget(QWidget):
    """
    Widget hiển thị khi đang load history
    
    ⏳ Đang tải lịch sử...
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup UI"""
        
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)
        
        label = QLabel("⏳ Đang tải lịch sử...")
        label.setFont(Fonts.header(size=16))
        label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        label.setAlignment(Qt.AlignCenter)
        
        layout.addWidget(label)
        
        self.setLayout(layout)
        self.setMinimumHeight(200)