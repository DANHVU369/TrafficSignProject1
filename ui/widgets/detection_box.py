"""
Detection Box Widget - Display detection results
Updated with new design system (NO GRADIENTS)
"""

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QScrollArea
from PyQt5.QtCore import Qt, pyqtSignal
import os

# Import new styles (NO Gradients!)
from ui.styles import Colors, StyleSheets, Fonts, Spacing, Typography


class DetectionBox(QFrame):
    """
    Widget hiển thị 1 detection result
    Clickable, với animation
    """
    
    # Signal
    clicked = pyqtSignal(dict)  # Emit detection data when clicked
    
    def __init__(self, detection_data, index=1, parent=None):
        """
        Initialize detection box
        
        Args:
            detection_data: Dict với keys:
                - class_name: Tên class (str)
                - confidence: Độ tin cậy (float 0-1)
                - bbox: [x1, y1, x2, y2]
                - class_id: ID của class (int, optional)
            index: Số thứ tự detection
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.detection_data = detection_data
        self.index = index
        
        # Extract data
        self.class_name = detection_data.get('class', 'Unknown')
        self.confidence = detection_data.get('confidence', 0.0)
        self.bbox = detection_data.get('bbox', [0, 0, 0, 0])
        
        self.setup_ui()
        self.apply_styles()
    
    def setup_ui(self):
        """Setup UI components"""
        
        # Main layout
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(Spacing.BASE, Spacing.BASE, Spacing.BASE, Spacing.BASE)
        main_layout.setSpacing(Spacing.SM)
        
        # ========== HEADER ==========
        header_layout = QHBoxLayout()
        header_layout.setSpacing(Spacing.XS)
        
        # Title label
        self.title_label = QLabel(f"🎯 #{self.index}: {self.class_name}")
        self.title_label.setFont(Fonts.heading(Typography.SIZE_BASE))
        self.title_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY};")
        
        header_layout.addWidget(self.title_label)
        header_layout.addStretch()
        
        # ========== DETAILS ROW ==========
        details_layout = QHBoxLayout()
        details_layout.setSpacing(Spacing.SM)
        
        # Confidence
        self.conf_widget = self._create_detail_widget(
            f"{self.confidence:.1%}",
            "Confidence",
            Colors.INFO
        )
        
        # Quality badge
        quality_text, quality_color = self._get_quality_info(self.confidence)
        self.quality_widget = self._create_detail_widget(
            quality_text,
            "Chất lượng",
            quality_color
        )
        
        # Position
        x1, y1, x2, y2 = self.bbox
        position_text = f"({int(x1)}, {int(y1)})"
        self.position_widget = self._create_detail_widget(
            position_text,
            "Vị trí",
            Colors.TEXT_SECONDARY
        )
        
        # Size
        width = int(x2 - x1)
        height = int(y2 - y1)
        size_text = f"{width}×{height}"
        self.size_widget = self._create_detail_widget(
            size_text,
            "Kích thước",
            Colors.TEXT_SECONDARY
        )
        
        details_layout.addWidget(self.conf_widget)
        details_layout.addWidget(self.quality_widget)
        details_layout.addWidget(self.position_widget)
        details_layout.addWidget(self.size_widget)
        details_layout.addStretch()
        
        # Add to main layout
        main_layout.addLayout(header_layout)
        main_layout.addLayout(details_layout)
        
        self.setLayout(main_layout)
    
    def _create_detail_widget(self, value_text, label_text, color):
        """
        Create small detail widget
        
        Returns:
            QWidget với value + label
        """
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(Spacing.SM, Spacing.XS, Spacing.SM, Spacing.XS)
        layout.setSpacing(2)
        
        # Value label (bold, colored)
        value_label = QLabel(value_text)
        value_label.setFont(Fonts.body())
        value_label.setStyleSheet(f"""
            font-weight: {Typography.WEIGHT_BOLD};
            color: {color};
        """)
        value_label.setAlignment(Qt.AlignCenter)
        
        # Name label (small, gray)
        name_label = QLabel(label_text)
        name_label.setFont(Fonts.small())
        name_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        name_label.setAlignment(Qt.AlignCenter)
        
        layout.addWidget(value_label)
        layout.addWidget(name_label)
        
        widget.setLayout(layout)
        widget.setStyleSheet(f"""
            QWidget {{
                background-color: {Colors.GRAY_50};
                border-radius: 6px;
                border: 1px solid {Colors.BORDER_LIGHT};
            }}
        """)
        
        return widget
    
    def _get_quality_info(self, confidence):
        """
        Get quality text and color based on confidence
        
        Returns:
            tuple: (quality_text, color)
        """
        if confidence >= 0.8:
            return ("⭐ Xuất sắc", Colors.SUCCESS)
        elif confidence >= 0.6:
            return ("✅ Tốt", Colors.INFO)
        elif confidence >= 0.4:
            return ("⚠️ Trung bình", Colors.WARNING)
        else:
            return ("❌ Thấp", Colors.DANGER)
    
    def apply_styles(self):
        """Apply custom styles - FLAT DESIGN (NO GRADIENTS)"""
        
        # Frame style with flat design
        self.setStyleSheet(f"""
            DetectionBox {{
                background-color: {Colors.SUCCESS_BG};
                border-radius: 8px;
                border-left: 4px solid {Colors.SUCCESS};
                margin: {Spacing.XS}px 0;
            }}
            DetectionBox:hover {{
                border-left: 6px solid {Colors.SUCCESS};
                background-color: {Colors.PRIMARY_BG};
            }}
        """)
        
        # Set frame properties
        self.setFrameStyle(QFrame.Box | QFrame.Plain)
        self.setLineWidth(0)
        

    
    def mousePressEvent(self, event):
        """Handle mouse click"""
        if event.button() == Qt.LeftButton:
            # Emit detection data
            self.clicked.emit(self.detection_data)
            
            # Visual feedback - animate
            self._animate_click()
        
        super().mousePressEvent(event)
    
    def _animate_click(self):
        """Animate click feedback"""
        original_style = self.styleSheet()
        
        self.setStyleSheet(f"""
            DetectionBox {{
                background-color: {Colors.PRIMARY_BG};
                border-radius: 8px;
                border-left: 6px solid {Colors.PRIMARY};
            }}
        """)
        
        # Reset after 200ms
        from PyQt5.QtCore import QTimer
        QTimer.singleShot(200, lambda: self.setStyleSheet(original_style))


# ================================================================
# WARNING BOX - Variant cho no detection
# ================================================================

class WarningBox(QFrame):
    """
    Warning box cho trường hợp không phát hiện
    """
    
    def __init__(self, title="⚠️ Không phát hiện biển báo",
                 message="", suggestions=None, parent=None):
        """
        Initialize warning box
        
        Args:
            title: Tiêu đề warning
            message: Nội dung message
            suggestions: List các suggestions (optional)
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.title = title
        self.message = message
        self.suggestions = suggestions or []
        
        self.setup_ui()
        self.apply_styles()
    
    def setup_ui(self):
        """Setup UI"""
        
        layout = QVBoxLayout()
        layout.setContentsMargins(Spacing.MD, Spacing.MD, Spacing.MD, Spacing.MD)
        layout.setSpacing(Spacing.SM)
        
        # Title
        title_label = QLabel(self.title)
        title_label.setFont(Fonts.heading(Typography.SIZE_BASE))
        title_label.setStyleSheet(f"color: {Colors.WARNING};")
        
        layout.addWidget(title_label)
        
        # Message
        if self.message:
            msg_label = QLabel(self.message)
            msg_label.setFont(Fonts.body())
            msg_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY};")
            msg_label.setWordWrap(True)
            layout.addWidget(msg_label)
        
        # Suggestions
        if self.suggestions:
            suggestions_label = QLabel("<b>💡 Gợi ý:</b>")
            suggestions_label.setFont(Fonts.body())
            layout.addWidget(suggestions_label)
            
            for suggestion in self.suggestions:
                bullet = QLabel(f"  • {suggestion}")
                bullet.setFont(Fonts.small())
                bullet.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
                bullet.setWordWrap(True)
                layout.addWidget(bullet)
        
        self.setLayout(layout)
    
    def apply_styles(self):
        """Apply styles - FLAT DESIGN"""
        
        self.setStyleSheet(f"""
            WarningBox {{
                background-color: {Colors.WARNING_BG};
                border-radius: 8px;
                border-left: 4px solid {Colors.WARNING};
                margin: {Spacing.XS}px 0;
            }}
        """)
        
        self.setFrameStyle(QFrame.Box | QFrame.Plain)
        self.setLineWidth(0)


# ================================================================
# DETECTION LIST CONTAINER
# ================================================================

class DetectionList(QWidget):
    """
    Container widget để hiển thị list các DetectionBoxes
    Auto scrollable
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Scroll area
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: transparent;
            }
        """)
        
        # Content widget
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout()
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(Spacing.XS)
        self.content_layout.addStretch()
        
        self.content_widget.setLayout(self.content_layout)
        self.scroll_area.setWidget(self.content_widget)
        
        # Main layout
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.scroll_area)
        self.setLayout(main_layout)
        
        self.detection_boxes = []
    
    def add_detection(self, detection_data, index=None):
        """
        Add detection box
        
        Args:
            detection_data: Detection dict
            index: Custom index (auto if None)
        """
        if index is None:
            index = len(self.detection_boxes) + 1
        
        box = DetectionBox(detection_data, index)
        
        # Insert before stretch
        self.content_layout.insertWidget(
            self.content_layout.count() - 1,
            box
        )
        
        self.detection_boxes.append(box)
        
        return box
    
    def add_detections(self, detections_list):
        """
        Add multiple detections
        
        Args:
            detections_list: List of detection dicts
        """
        for i, det in enumerate(detections_list, 1):
            self.add_detection(det, i)
    
    def add_warning(self, title="⚠️ Không phát hiện",
                    message="", suggestions=None):
        """
        Add warning box
        
        Args:
            title: Warning title
            message: Warning message
            suggestions: List of suggestions
        """
        warning = WarningBox(title, message, suggestions)
        
        self.content_layout.insertWidget(
            self.content_layout.count() - 1,
            warning
        )
    
    def clear(self):
        """Clear all detections"""
        for box in self.detection_boxes:
            self.content_layout.removeWidget(box)
            box.deleteLater()
        
        self.detection_boxes.clear()
    
    def get_count(self):
        """Get number of detections"""
        return len(self.detection_boxes)


# ================================================================
# END OF FILE
# ================================================================