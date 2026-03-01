"""
Session Stat Card Widget - Hiển thị thống kê session
Features: Animated count, color-coded, clickable to filter
"""

from PyQt5.QtWidgets import QFrame, QVBoxLayout, QLabel
from PyQt5.QtCore import Qt, pyqtSignal, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt5.QtGui import QCursor
import sys
import os
from styles import StyleSheets
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from ui.styles import Colors, Fonts, apply_shadow


class SessionStatCard(QFrame):
    """
    Card hiển thị 1 metric thống kê
    
    Layout:
    ┌──────────┐
    │    47    │  ← Large animated number
    │   Total  │  ← Label line 1
    │ Captures │  ← Label line 2
    └──────────┘
    """
    
    # Signals
    clicked = pyqtSignal(str)  # Emit filter type
    
    def __init__(self, value=0, label="", sublabel="", icon="", 
                 color=None, filter_type=None, parent=None):
        """
        Initialize session stat card
        
        Args:
            value: Initial value
            label: Main label
            sublabel: Sub label (optional)
            icon: Emoji icon
            color: Card color
            filter_type: Filter type to emit on click
            parent: Parent widget
        """
        super().__init__(parent)
        
        self._value = value
        self._animated_value = 0
        self.label = label
        self.sublabel = sublabel
        self.icon = icon
        self.color = color or Colors.PRIMARY_START
        self.filter_type = filter_type
        
        self.setup_ui()
        self.apply_styles()
        
        # Make clickable if has filter
        if self.filter_type:
            self.mousePressEvent = lambda e: self.clicked.emit(self.filter_type)
    
    def setup_ui(self):
        """Setup UI"""
        
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(3)
        
        # Value label (compact)
        self.value_label = QLabel(f"{self.icon} {self._value}")
        self.value_label.setAlignment(Qt.AlignCenter)
        self.value_label.setFont(Fonts.metric(size=22, bold=True))
        self.value_label.setStyleSheet(f"color: {self.color};")
        
        # Main label (compact)
        main_label = QLabel(self.label)
        main_label.setAlignment(Qt.AlignCenter)
        main_label.setFont(Fonts.body(size=11, bold=True))
        main_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY};")
        
        layout.addWidget(self.value_label)
        layout.addWidget(main_label)
        
        # Sub label (optional, compact)
        if self.sublabel:
            sub_label = QLabel(self.sublabel)
            sub_label.setAlignment(Qt.AlignCenter)
            sub_label.setFont(Fonts.body(size=10))
            sub_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
            layout.addWidget(sub_label)
        
        self.setLayout(layout)
    
    def update_value(self, new_value, animate=True):
        """
        Update card value with optional animation
        
        Args:
            new_value: New value to display
            animate: Whether to animate the change
        """
        if animate and new_value != self._value:
            self.animate_to(new_value)
        else:
            self._value = new_value
            self._animated_value = new_value
            self.value_label.setText(f"{self.icon} {new_value}")
    
    def animate_to(self, target_value):
        """
        Animate value change
        
        Args:
            target_value: Target value
        """
        self._value = target_value
        
        # Create animation
        self.animation = QPropertyAnimation(self, b"animatedValue")
        self.animation.setDuration(500)  # 500ms
        self.animation.setStartValue(self._animated_value)
        self.animation.setEndValue(target_value)
        self.animation.setEasingCurve(QEasingCurve.OutCubic)
        self.animation.start()
    
    @pyqtProperty(int)
    def animatedValue(self):
        """Property for animation"""
        return self._animated_value
    
    @animatedValue.setter
    def animatedValue(self, value):
        """Setter for animated value"""
        self._animated_value = value
        self.value_label.setText(f"{self.icon} {value}")
    
    def apply_styles(self):
        """Apply card styles"""
        
        self.setStyleSheet(f"""
            SessionStatCard {{
                background-color: {Colors.WHITE};
                border-radius: 12px;
                border: 2px solid {Colors.LIGHT};
            }}
            SessionStatCard:hover {{
                border: 2px solid {self.color};
            }}
        """)
        
        self.setMinimumHeight(85)
        self.setMinimumWidth(110)
        self.setMaximumWidth(150)
        apply_shadow(self, blur=10, opacity=0.08)


class SessionStatsRow(QFrame):
    """
    Container cho 4 session stat cards
    
    Layout:
    ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐
    │  47  │ │  15  │ │  10  │ │  22  │
    │Total │ │Camera│ │Upload│ │Snap  │
    └──────┘ └──────┘ └──────┘ └──────┘
    """
    
    # Signals
    filter_clicked = pyqtSignal(str)  # Emit filter type
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.cards = []
        self.setup_ui()
    
    def setup_ui(self):
        """Setup UI"""
        
        from PyQt5.QtWidgets import QHBoxLayout
        
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # Total captures card
        self.total_card = SessionStatCard(
            value=0,
            label="Total",
            sublabel="Captures",
            icon="📊",
            color=Colors.PRIMARY_START,
            filter_type="all"
        )
        self.total_card.clicked.connect(self.filter_clicked.emit)
        
        # Camera card
        self.camera_card = SessionStatCard(
            value=0,
            label="Camera",
            sublabel="Webcam",
            icon="📹",
            color=Colors.PRIMARY_START,
            filter_type="camera"
        )
        self.camera_card.clicked.connect(self.filter_clicked.emit)
        
        # Upload card
        self.upload_card = SessionStatCard(
            value=0,
            label="Upload",
            sublabel="Images",
            icon="📤",
            color=Colors.INFO,
            filter_type="upload"
        )
        self.upload_card.clicked.connect(self.filter_clicked.emit)
        
        # Snapshot card
        self.snapshot_card = SessionStatCard(
            value=0,
            label="Snapshot",
            sublabel="Camera",
            icon="📸",
            color=Colors.WARNING,
            filter_type="snapshot"
        )
        self.snapshot_card.clicked.connect(self.filter_clicked.emit)
        
        self.cards = [
            self.total_card,
            self.camera_card,
            self.upload_card,
            self.snapshot_card
        ]
        
        layout.addWidget(self.total_card)
        layout.addWidget(self.camera_card)
        layout.addWidget(self.upload_card)
        layout.addWidget(self.snapshot_card)
        layout.addStretch()
        
        self.setLayout(layout)
    
    def update_stats(self, stats, animate=True):
        """
        Update all cards with statistics
        
        Args:
            stats: Statistics dict from HistoryManager
            animate: Whether to animate changes
        """
        # Total
        total = stats.get('total_captures', 0)
        self.total_card.update_value(total, animate)
        
        # By source
        by_source = stats.get('by_source', {})
        camera = by_source.get('camera', 0) + by_source.get('webcam', 0)
        upload = by_source.get('upload', 0)
        snapshot = by_source.get('snapshot', 0)
        
        self.camera_card.update_value(camera, animate)
        self.upload_card.update_value(upload, animate)
        self.snapshot_card.update_value(snapshot, animate)


class FilterPanel(QFrame):
    """
    Panel chứa filters và actions
    
    Layout:
    ┌────────────────────────────────────┐
    │ Filter: [All ▾] Sort: [Newest ▾]  │
    │ [🗑️ Clear All] [📥 Export CSV]    │
    └────────────────────────────────────┘
    """
    
    # Signals
    filter_changed = pyqtSignal(str)  # source filter
    sort_changed = pyqtSignal(str)    # sort method
    clear_all_clicked = pyqtSignal()
    export_clicked = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.apply_styles()
    
    def setup_ui(self):
        """Setup UI"""
        
        from PyQt5.QtWidgets import QHBoxLayout, QVBoxLayout, QComboBox, QPushButton
        
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # ========== FILTERS ROW ==========
        filters_row = QHBoxLayout()
        filters_row.setSpacing(10)
        
        # Filter label
        filter_label = QLabel("🔍 Filter:")
        filter_label.setFont(Fonts.body(size=12, bold=True))
        filter_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY};")
        
        # Source filter dropdown
        self.filter_combo = QComboBox()
        self.filter_combo.addItems([
            "All sources",
            "📹 Camera only",
            "📤 Upload only",
            "📸 Snapshot only"
        ])
        self.filter_combo.setMinimumWidth(150)
        self.filter_combo.setStyleSheet(f"""
            QComboBox {{
                padding: 8px;
                border: 2px solid {Colors.LIGHT};
                border-radius: 6px;
                background-color: {Colors.WHITE};
                font-size: 12px;
            }}
            QComboBox:hover {{
                border: 2px solid {Colors.PRIMARY_START};
            }}
            QComboBox::drop-down {{
                border: none;
            }}
            QComboBox::down-arrow {{
                image: none;
                border: none;
            }}
        """)
        self.filter_combo.currentIndexChanged.connect(self.on_filter_changed)
        
        # Sort label
        sort_label = QLabel("🔀 Sort:")
        sort_label.setFont(Fonts.body(size=12, bold=True))
        sort_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY};")
        
        # Sort dropdown
        self.sort_combo = QComboBox()
        self.sort_combo.addItems([
            "⏰ Newest first",
            "⏱️ Oldest first",
            "📊 Most detections",
            "⭐ Highest confidence"
        ])
        self.sort_combo.setMinimumWidth(150)
        self.sort_combo.setStyleSheet(f"""
            QComboBox {{
                padding: 8px;
                border: 2px solid {Colors.LIGHT};
                border-radius: 6px;
                background-color: {Colors.WHITE};
                font-size: 12px;
            }}
            QComboBox:hover {{
                border: 2px solid {Colors.PRIMARY_START};
            }}
        """)
        self.sort_combo.currentIndexChanged.connect(self.on_sort_changed)
        
        filters_row.addWidget(filter_label)
        filters_row.addWidget(self.filter_combo)
        filters_row.addSpacing(20)
        filters_row.addWidget(sort_label)
        filters_row.addWidget(self.sort_combo)
        filters_row.addStretch()
        
        # ========== ACTIONS ROW ==========
        actions_row = QHBoxLayout()
        actions_row.setSpacing(10)
        
        # Clear all button
        self.btn_clear = QPushButton("🗑️ Clear All")
        self.btn_clear.setMinimumHeight(38)
        self.btn_clear.setStyleSheet(StyleSheets.button_danger(38))
        self.btn_clear.clicked.connect(self.clear_all_clicked.emit)
        
        # Export button
        self.btn_export = QPushButton("📥 Export CSV")
        self.btn_export.setMinimumHeight(38)
        self.btn_export.setStyleSheet(StyleSheets.button_success(38))
        self.btn_export.clicked.connect(self.export_clicked.emit)
        
        actions_row.addWidget(self.btn_clear)
        actions_row.addWidget(self.btn_export)
        actions_row.addStretch()
        
        # Add to main
        main_layout.addLayout(filters_row)
        main_layout.addLayout(actions_row)
        
        self.setLayout(main_layout)
    
    def on_filter_changed(self, index):
        """Handle filter change"""
        
        filters = ['all', 'camera', 'upload', 'snapshot']
        if index < len(filters):
            self.filter_changed.emit(filters[index])
    
    def on_sort_changed(self, index):
        """Handle sort change"""
        
        sorts = ['newest', 'oldest', 'most_detections', 'highest_confidence']
        if index < len(sorts):
            self.sort_changed.emit(sorts[index])
    
    def apply_styles(self):
        """Apply panel styles"""
        
        self.setStyleSheet(f"""
            FilterPanel {{
                background-color: {Colors.BG_PRIMARY};
                border: 2px solid {Colors.LIGHT};
                border-radius: 10px;
            }}
        """)