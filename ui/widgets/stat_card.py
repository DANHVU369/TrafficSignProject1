"""
Stat Card Widget - Display statistics on Home Tab
Clean, modern design with icon + value + label
"""

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from ui.styles import Colors, Fonts, Typography, Spacing


class StatCard(QWidget):
    """
    Statistics display card
    
    Layout:
    ┌─────────────────┐
    │  📊  1,234      │  ← Icon + Value
    │  Total Detects  │  ← Label
    └─────────────────┘
    """
    
    def __init__(self, icon, value, label, color=None, parent=None):
        """
        Initialize stat card
        
        Args:
            icon: Emoji icon
            value: Stat value (number or string)
            label: Description label
            color: Accent color
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.icon = icon
        self.value = value
        self.label_text = label
        self.color = color or Colors.PRIMARY
        
        self.setup_ui()
        
    def setup_ui(self):
        """Setup card UI"""
        
        # Main layout
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(Spacing.LG, Spacing.LG, Spacing.LG, Spacing.LG)
        main_layout.setSpacing(Spacing.SM)
        
        # Top row: Icon + Value
        top_layout = QHBoxLayout()
        top_layout.setSpacing(Spacing.SM)
        
        # Icon
        self.icon_label = QLabel(self.icon)
        self.icon_label.setFont(QFont(Typography.FONT_FAMILY, 32))
        self.icon_label.setStyleSheet(f"color: {self.color};")
        
        # Value
        self.value_label = QLabel(str(self.value))
        self.value_label.setFont(Fonts.heading(Typography.SIZE_2XL))
        self.value_label.setStyleSheet(f"""
            color: {Colors.TEXT_PRIMARY};
            font-weight: bold;
        """)
        
        top_layout.addWidget(self.icon_label)
        top_layout.addWidget(self.value_label)
        top_layout.addStretch()
        
        # Label
        self.label = QLabel(self.label_text)
        self.label.setFont(Fonts.body())
        self.label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        
        # Add to main layout
        main_layout.addLayout(top_layout)
        main_layout.addWidget(self.label)
        
        self.setLayout(main_layout)
        
        # Card styling
        self.setMinimumSize(200, 120)
        self.setStyleSheet(f"""
            StatCard {{
                background-color: white;
                border-radius: 12px;
                border: 1px solid {Colors.BORDER};
            }}
            StatCard:hover {{
                border: 2px solid {self.color};
                background-color: {Colors.GRAY_50};
            }}
        """)
        
    def update_value(self, new_value):
        """Update stat value"""
        self.value = new_value
        self.value_label.setText(str(new_value))


class InfoCard(QWidget):
    """
    Information card with title and content
    Used for model info, system status, etc.
    """
    
    def __init__(self, title, content_lines, icon=None, parent=None):
        """
        Initialize info card
        
        Args:
            title: Card title
            content_lines: List of (label, value) tuples
            icon: Optional emoji icon
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.title = title
        self.content_lines = content_lines
        self.icon = icon
        
        self.setup_ui()
        
    def setup_ui(self):
        """Setup UI"""
        
        layout = QVBoxLayout()
        layout.setContentsMargins(Spacing.LG, Spacing.LG, Spacing.LG, Spacing.LG)
        layout.setSpacing(Spacing.MD)
        
        # Header
        header_layout = QHBoxLayout()
        
        if self.icon:
            icon_label = QLabel(self.icon)
            icon_label.setFont(QFont(Typography.FONT_FAMILY, 24))
            header_layout.addWidget(icon_label)
        
        title_label = QLabel(self.title)
        title_label.setFont(Fonts.heading(Typography.SIZE_LG))
        title_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-weight: bold;")
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        
        layout.addLayout(header_layout)
        
        # Content lines
        for label, value in self.content_lines:
            line_layout = QHBoxLayout()
            
            label_widget = QLabel(label + ":")
            label_widget.setFont(Fonts.body())
            label_widget.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
            
            value_widget = QLabel(str(value))
            value_widget.setFont(Fonts.body())
            value_widget.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-weight: 600;")
            
            line_layout.addWidget(label_widget)
            line_layout.addWidget(value_widget)
            line_layout.addStretch()
            
            layout.addLayout(line_layout)
        
        self.setLayout(layout)
        
        # Styling
        self.setStyleSheet(f"""
            InfoCard {{
                background-color: white;
                border-radius: 12px;
                border: 1px solid {Colors.BORDER};
            }}
        """)


class ActivityItem(QWidget):
    """
    Recent activity item for Home Tab
    Shows thumbnail + info + timestamp
    """
    
    def __init__(self, thumbnail, title, subtitle, timestamp, parent=None):
        """
        Initialize activity item
        
        Args:
            thumbnail: QPixmap thumbnail image
            title: Main title (e.g., "3 detections")
            subtitle: Subtitle (e.g., "Upload")
            timestamp: Time string (e.g., "2 minutes ago")
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.thumbnail = thumbnail
        self.title = title
        self.subtitle = subtitle
        self.timestamp = timestamp
        
        self.setup_ui()
        
    def setup_ui(self):
        """Setup UI"""
        
        layout = QHBoxLayout()
        layout.setContentsMargins(Spacing.MD, Spacing.MD, Spacing.MD, Spacing.MD)
        layout.setSpacing(Spacing.MD)
        
        # Thumbnail
        thumb_label = QLabel()
        if self.thumbnail:
            thumb_label.setPixmap(self.thumbnail.scaled(
                60, 60, Qt.KeepAspectRatio, Qt.SmoothTransformation
            ))
        else:
            thumb_label.setText("📷")
            thumb_label.setFont(QFont(Typography.FONT_FAMILY, 32))
        thumb_label.setFixedSize(60, 60)
        thumb_label.setStyleSheet(f"""
            background-color: {Colors.GRAY_100};
            border-radius: 8px;
        """)
        thumb_label.setAlignment(Qt.AlignCenter)
        
        # Info layout
        info_layout = QVBoxLayout()
        info_layout.setSpacing(Spacing.XS)
        
        # Title
        title_label = QLabel(self.title)
        title_label.setFont(Fonts.body())
        title_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-weight: 600;")
        
        # Subtitle
        subtitle_label = QLabel(self.subtitle)
        subtitle_label.setFont(Fonts.small())
        subtitle_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        
        info_layout.addWidget(title_label)
        info_layout.addWidget(subtitle_label)
        
        # Timestamp
        time_label = QLabel(self.timestamp)
        time_label.setFont(Fonts.small())
        time_label.setStyleSheet(f"color: {Colors.TEXT_TERTIARY};")
        time_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        
        # Add to main layout
        layout.addWidget(thumb_label)
        layout.addLayout(info_layout, 1)
        layout.addWidget(time_label)
        
        self.setLayout(layout)
        
        # Styling
        self.setStyleSheet(f"""
            ActivityItem {{
                background-color: white;
                border-radius: 8px;
                border: 1px solid {Colors.BORDER};
            }}
            ActivityItem:hover {{
                background-color: {Colors.GRAY_50};
                border: 1px solid {Colors.PRIMARY};
            }}
        """)
        self.setMinimumHeight(80)
