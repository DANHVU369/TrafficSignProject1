"""
Navigation Card Widget - Clickable card for Home Tab
Beautiful gradient cards with hover effects
"""

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import Qt, pyqtSignal, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QFont, QCursor

from ui.styles import Colors, Fonts, Typography, Spacing


class NavigationCard(QWidget):
    """
    Clickable navigation card with icon, title, description
    
    Features:
    - Gradient background
    - Hover animation (scale + shadow)
    - Click signal
    - Icon + Title + Description
    """
    
    clicked = pyqtSignal()
    
    def __init__(self, icon, title, description, gradient_colors=None, parent=None):
        """
        Initialize navigation card
        
        Args:
            icon: Emoji or icon text (e.g., "📤")
            title: Card title (e.g., "Upload Image")
            description: Short description
            gradient_colors: Tuple of (color1, color2) for gradient
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.icon = icon
        self.title = title
        self.description = description
        self.gradient_colors = gradient_colors or (Colors.PRIMARY, Colors.ACCENT)
        
        self.setup_ui()
        self.is_hovered = False
        
    def setup_ui(self):
        """Setup card UI"""
        
        # Main layout
        layout = QVBoxLayout()
        layout.setContentsMargins(Spacing.LG, Spacing.LG, Spacing.LG, Spacing.LG)
        layout.setSpacing(Spacing.SM)
        layout.setAlignment(Qt.AlignCenter)
        
        # Icon label
        self.icon_label = QLabel(self.icon)
        self.icon_label.setAlignment(Qt.AlignCenter)
        self.icon_label.setFont(QFont(Typography.FONT_FAMILY, 48))
        self.icon_label.setStyleSheet(f"color: white;")
        
        # Title label
        self.title_label = QLabel(self.title)
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setFont(Fonts.heading(Typography.SIZE_LG))
        self.title_label.setStyleSheet(f"""
            color: white;
            font-weight: bold;
            margin-top: {Spacing.SM}px;
        """)
        
        # Description label
        self.desc_label = QLabel(self.description)
        self.desc_label.setAlignment(Qt.AlignCenter)
        self.desc_label.setFont(Fonts.small())
        self.desc_label.setWordWrap(True)
        self.desc_label.setStyleSheet(f"""
            color: rgba(255, 255, 255, 0.9);
            margin-top: {Spacing.XS}px;
        """)
        
        # Add to layout
        layout.addWidget(self.icon_label)
        layout.addWidget(self.title_label)
        layout.addWidget(self.desc_label)
        layout.addStretch()
        
        self.setLayout(layout)
        
        # Card styling
        self.setMinimumSize(250, 200)
        self.setMaximumSize(350, 250)
        self.setCursor(QCursor(Qt.PointingHandCursor))
        
        # Apply gradient background
        color1, color2 = self.gradient_colors
        self.setStyleSheet(f"""
            NavigationCard {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 {color1},
                    stop:1 {color2}
                );
                border-radius: 16px;
                border: 2px solid rgba(255, 255, 255, 0.1);
            }}
            NavigationCard:hover {{
                border: 2px solid rgba(255, 255, 255, 0.3);
            }}
        """)
        
    def enterEvent(self, event):
        """Mouse enter - show hover effect"""
        self.is_hovered = True
        self.setStyleSheet(f"""
            NavigationCard {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 {self.gradient_colors[0]},
                    stop:1 {self.gradient_colors[1]}
                );
                border-radius: 16px;
                border: 3px solid rgba(255, 255, 255, 0.5);
            }}
        """)
        super().enterEvent(event)
        
    def leaveEvent(self, event):
        """Mouse leave - remove hover effect"""
        self.is_hovered = False
        self.setStyleSheet(f"""
            NavigationCard {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 {self.gradient_colors[0]},
                    stop:1 {self.gradient_colors[1]}
                );
                border-radius: 16px;
                border: 2px solid rgba(255, 255, 255, 0.1);
            }}
        """)
        super().leaveEvent(event)
        
    def mousePressEvent(self, event):
        """Handle click"""
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class QuickActionCard(QWidget):
    """
    Smaller action card for quick actions
    Single icon + label, compact design
    """
    
    clicked = pyqtSignal()
    
    def __init__(self, icon, label, color=None, parent=None):
        """
        Initialize quick action card
        
        Args:
            icon: Emoji icon
            label: Action label
            color: Background color
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.icon = icon
        self.label_text = label
        self.color = color or Colors.PRIMARY
        
        self.setup_ui()
        
    def setup_ui(self):
        """Setup UI"""
        
        layout = QVBoxLayout()
        layout.setContentsMargins(Spacing.MD, Spacing.MD, Spacing.MD, Spacing.MD)
        layout.setSpacing(Spacing.XS)
        layout.setAlignment(Qt.AlignCenter)
        
        # Icon
        icon_label = QLabel(self.icon)
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setFont(QFont(Typography.FONT_FAMILY, 32))
        icon_label.setStyleSheet("color: white;")
        
        # Label
        text_label = QLabel(self.label_text)
        text_label.setAlignment(Qt.AlignCenter)
        text_label.setFont(Fonts.body())
        text_label.setStyleSheet("color: white; font-weight: 600;")
        
        layout.addWidget(icon_label)
        layout.addWidget(text_label)
        
        self.setLayout(layout)
        
        # Styling
        self.setMinimumSize(120, 100)
        self.setMaximumSize(180, 130)
        self.setCursor(QCursor(Qt.PointingHandCursor))
        
        self.setStyleSheet(f"""
            QuickActionCard {{
                background-color: {self.color};
                border-radius: 12px;
                border: 2px solid rgba(255, 255, 255, 0.1);
            }}
            QuickActionCard:hover {{
                background-color: {self.color};
                border: 2px solid rgba(255, 255, 255, 0.3);
            }}
        """)
        
    def mousePressEvent(self, event):
        """Handle click"""
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)
