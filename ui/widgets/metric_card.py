"""
Metric Card Widget - Display metrics in cards
Updated with new design system
"""

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QCursor

# Import new styles
from ui.styles import (
    Colors,
    StyleSheets,
    Fonts,
    Spacing,
    Typography,
    apply_shadow
)


class MetricCard(QFrame):
    """
    Card widget để hiển thị 1 metric
    Clickable, với icon và value lớn
    """
    
    # Signal
    clicked = pyqtSignal()
    
    def __init__(self, label="Metric", icon="📊", value="0", color=None, parent=None):
        """
        Initialize metric card
        
        Args:
            label: Label text
            icon: Emoji icon
            value: Initial value (string or number)
            color: Custom color (hex string)
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.label_text = label
        self.icon = icon
        self.current_value = value
        self.color = color or Colors.PRIMARY
        
        self.setup_ui()
        self.apply_styles()
    
    def setup_ui(self):
        """Setup UI components"""
        
        # Main layout
        layout = QVBoxLayout()
        layout.setContentsMargins(Spacing.MD, Spacing.MD, Spacing.MD, Spacing.MD)
        layout.setSpacing(Spacing.XS)
        
        # Value label (lớn, bold)
        self.value_label = QLabel(f"{self.icon} {self.current_value}")
        self.value_label.setAlignment(Qt.AlignCenter)
        self.value_label.setFont(Fonts.metric(Typography.SIZE_2XL))  # FIXED: No 'bold' parameter
        
        # Metric name label (nhỏ hơn)
        self.name_label = QLabel(self.label_text)
        self.name_label.setAlignment(Qt.AlignCenter)
        self.name_label.setFont(Fonts.body())
        
        layout.addWidget(self.value_label)
        layout.addWidget(self.name_label)
        
        self.setLayout(layout)
        
        # Set fixed height để đồng bộ
        self.setMinimumHeight(120)
        self.setMaximumHeight(140)
    
    def apply_styles(self):
        """Apply custom styles"""
        
        # Card background
        self.setStyleSheet(f"""
            MetricCard {{
                background-color: {Colors.BG_SECONDARY};
                border-radius: 12px;
                border: 2px solid {Colors.BORDER};
            }}
            MetricCard:hover {{
                border: 2px solid {self.color};
                background-color: {Colors.PRIMARY_BG};
            }}
        """)
        
        # Value label color
        self.value_label.setStyleSheet(f"""
            QLabel {{
                color: {self.color};
                background: transparent;
                font-weight: {Typography.WEIGHT_BOLD};
            }}
        """)
        
        # Name label color
        self.name_label.setStyleSheet(f"""
            QLabel {{
                color: {Colors.TEXT_SECONDARY};
                background: transparent;
                font-weight: {Typography.WEIGHT_SEMIBOLD};
            }}
        """)
        
        # Apply shadow effect
        apply_shadow(self, blur=10, offset=(0, 4), opacity=0.08)
        
        
    
    def set_value(self, value):
        """
        Update metric value
        
        Args:
            value: New value (string hoặc number)
        """
        self.current_value = str(value)
        self.value_label.setText(f"{self.icon} {self.current_value}")
    
    def set_color(self, color):
        """
        Change card color
        
        Args:
            color: Hex color string
        """
        self.color = color
        self.apply_styles()
    
    def set_icon(self, icon):
        """
        Change icon
        
        Args:
            icon: Emoji or text icon
        """
        self.icon = icon
        self.value_label.setText(f"{self.icon} {self.current_value}")
    
    def mousePressEvent(self, event):
        """Handle mouse click"""
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


# ================================================================
# SPECIALIZED METRIC CARDS
# ================================================================

class FPSCard(MetricCard):
    """Card chuyên dụng cho FPS"""
    
    def __init__(self, parent=None):
        super().__init__(
            label="FPS",
            icon="⚡",
            value="0.0",
            color=Colors.SUCCESS,
            parent=parent
        )
    
    def update_fps(self, fps):
        """Update FPS value"""
        self.set_value(f"{fps:.1f}")


class InferenceCard(MetricCard):
    """Card chuyên dụng cho Inference time"""
    
    def __init__(self, parent=None):
        super().__init__(
            label="Inference",
            icon="⏱️",
            value="0ms",
            color=Colors.INFO,
            parent=parent
        )
    
    def update_time(self, time_ms):
        """Update inference time"""
        self.set_value(f"{time_ms:.0f}ms")


class DetectionCard(MetricCard):
    """Card chuyên dụng cho Detection count"""
    
    def __init__(self, parent=None):
        super().__init__(
            label="Detections",
            icon="🎯",
            value="0",
            color=Colors.WARNING,
            parent=parent
        )
    
    def update_count(self, count):
        """Update detection count"""
        self.set_value(str(count))


class CaptureCard(MetricCard):
    """Card chuyên dụng cho Capture count"""
    
    def __init__(self, parent=None):
        super().__init__(
            label="Captures",
            icon="📸",
            value="0",
            color="#9c27b0",  # Purple
            parent=parent
        )
    
    def update_count(self, count):
        """Update capture count"""
        self.set_value(str(count))


class ConfidenceCard(MetricCard):
    """Card chuyên dụng cho Average Confidence"""
    
    def __init__(self, parent=None):
        super().__init__(
            label="Avg Confidence",
            icon="💯",
            value="0%",
            color=Colors.INFO,
            parent=parent
        )
    
    def update_confidence(self, conf):
        """Update confidence value (0-1 or 0-100)"""
        if conf <= 1.0:
            conf = conf * 100
        self.set_value(f"{conf:.0f}%")


# ================================================================
# METRIC ROW CONTAINER
# ================================================================

class MetricRow(QWidget):
    """
    Container widget để hiển thị nhiều MetricCards trong 1 hàng
    Auto spacing và sizing
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.layout = QHBoxLayout()
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(Spacing.SM)
        
        self.setLayout(self.layout)
        
        self.cards = []
    
    def add_card(self, card):
        """
        Add metric card to row
        
        Args:
            card: MetricCard instance
        """
        self.layout.addWidget(card)
        self.cards.append(card)
    
    def add_stretch(self):
        """Add stretch to push cards together"""
        self.layout.addStretch()
    
    def clear_cards(self):
        """Remove all cards"""
        for card in self.cards:
            self.layout.removeWidget(card)
            card.deleteLater()
        self.cards.clear()


# ================================================================
# END OF FILE
# ================================================================