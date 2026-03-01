"""
Statistics Tab - Model statistics và class list (trimmed)
Removed: Training Results and Confusion Matrix sections
Keeps: Model info, metric cards, and classes list (43)
"""

import logging
from pathlib import Path

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QGroupBox, QScrollArea, QGridLayout, QFrame
)
from PyQt5.QtCore import Qt

# Import new styles
from ui.styles import (
    Colors,
    StyleSheets,
    Fonts,
    Spacing,
    Typography,
    apply_shadow
)

# Setup logger
logger = logging.getLogger(__name__)


class StatisticCard(QFrame):
    """
    Card hiển thị 1 metric lớn
    """
    def __init__(self, value, label, description="", icon="📊", color=None, parent=None):
        super().__init__(parent)

        self.value_text = value
        self.label_text = label
        self.description = description
        self.icon = icon
        self.color = color or Colors.PRIMARY

        self.setup_ui()
        self.apply_styles()

    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(Spacing.LG, Spacing.LG, Spacing.LG, Spacing.LG)
        layout.setSpacing(Spacing.SM)

        value_label = QLabel(f"{self.icon} {self.value_text}")
        value_label.setAlignment(Qt.AlignCenter)
        value_label.setFont(Fonts.metric(Typography.SIZE_3XL))
        value_label.setStyleSheet(f"color: {self.color};")

        label = QLabel(self.label_text)
        label.setAlignment(Qt.AlignCenter)
        label.setFont(Fonts.body())
        label.setStyleSheet(f"""
            font-weight: {Typography.WEIGHT_SEMIBOLD};
            color: {Colors.TEXT_PRIMARY};
        """)

        if self.description:
            desc_label = QLabel(self.description)
            desc_label.setAlignment(Qt.AlignCenter)
            desc_label.setFont(Fonts.small())
            desc_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
            desc_label.setWordWrap(True)
            layout.addWidget(value_label)
            layout.addWidget(label)
            layout.addWidget(desc_label)
        else:
            layout.addWidget(value_label)
            layout.addWidget(label)

        self.setLayout(layout)

    def apply_styles(self):
        self.setStyleSheet(f"""
            StatisticCard {{
                background-color: {Colors.BG_SECONDARY};
                border-radius: 12px;
                border: 2px solid {Colors.BORDER};
            }}
            StatisticCard:hover {{
                border: 2px solid {self.color};
            }}
        """)
        self.setMinimumHeight(150)
        apply_shadow(self, blur=10, opacity=0.08)


class ClassCard(QFrame):
    """Card hiển thị 1 class"""
    def __init__(self, class_id, class_name, parent=None):
        super().__init__(parent)
        self.class_id = class_id
        self.class_name = class_name
        self.setup_ui()
        self.apply_styles()

    def setup_ui(self):
        layout = QHBoxLayout()
        layout.setContentsMargins(Spacing.SM, Spacing.SM, Spacing.SM, Spacing.SM)
        layout.setSpacing(Spacing.SM)

        id_label = QLabel(f"#{self.class_id}")
        id_label.setFont(Fonts.body())
        id_label.setMinimumWidth(40)
        id_label.setStyleSheet(f"""
            QLabel {{
                background-color: {Colors.PRIMARY};
                color: {Colors.TEXT_WHITE};
                padding: {Spacing.XS}px;
                border-radius: 6px;
                font-weight: {Typography.WEIGHT_BOLD};
            }}
        """)
        id_label.setAlignment(Qt.AlignCenter)

        name_label = QLabel(self.class_name)
        name_label.setFont(Fonts.body())
        name_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY};")

        layout.addWidget(id_label)
        layout.addWidget(name_label)
        layout.addStretch()
        self.setLayout(layout)

    def apply_styles(self):
        self.setStyleSheet(f"""
            ClassCard {{
                background-color: {Colors.SUCCESS_BG};
                border-radius: 8px;
                border-left: 4px solid {Colors.SUCCESS};
                margin: {Spacing.XS}px 0;
            }}
            ClassCard:hover {{
                background-color: {Colors.PRIMARY_BG};
                border-left-color: {Colors.PRIMARY};
            }}
        """)


class StatisticsTab(QWidget):
    """
    Statistics Tab - trimmed to show model info, metrics, and class list only
    """
    def __init__(self, detector, parent=None):
        super().__init__(parent)
        self.detector = detector
        self.model_path = Path('runs/detect/train')

        self.setup_ui()
        self.load_statistics()
        logger.info("StatisticsTab initialized")

    def setup_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(Spacing.MD, Spacing.MD, Spacing.MD, Spacing.MD)
        main_layout.setSpacing(Spacing.MD)

        # Header
        header = QLabel("📊 THỐNG KÊ MODEL")
        header.setFont(Fonts.heading(Typography.SIZE_XL))
        header.setStyleSheet(StyleSheets.header_label())
        header.setAlignment(Qt.AlignCenter)

        # Model info card/group
        info_group = QGroupBox("ℹ️ Thông tin Model")
        info_group.setStyleSheet(StyleSheets.groupbox())
        info_layout = QVBoxLayout()

        info_text = """
<b> Model:</b> YOLOv8n (Nano)
<b> Dataset:</b> GTSRB (German Traffic Sign Recognition Benchmark)
<b> Classes:</b> 43 classes
<b> Image Size:</b> 640×640px
<b> Framework:</b> Ultralytics YOLOv8
        """
        info_label = QLabel(info_text)
        info_label.setFont(Fonts.body())
        info_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY};")
        info_layout.addWidget(info_label)
        info_group.setLayout(info_layout)

        # Metric cards row
        metrics_layout = QHBoxLayout()
        metrics_layout.setSpacing(Spacing.MD)

        self.map50_card = StatisticCard("99.34%", "mAP50", "Mean Average Precision @ IoU 0.50", "🎯", Colors.SUCCESS)
        self.map5095_card = StatisticCard("95.85%", "mAP50-95", "Mean Average Precision @ IoU 0.50:0.95", "📊", Colors.INFO)
        self.precision_card = StatisticCard("99.1%", "Precision", "Tỷ lệ dự đoán đúng", "✅", Colors.WARNING)
        self.recall_card = StatisticCard("98.5%", "Recall", "Tỷ lệ phát hiện được", "🔍", "#9c27b0")

        metrics_layout.addWidget(self.map50_card)
        metrics_layout.addWidget(self.map5095_card)
        metrics_layout.addWidget(self.precision_card)
        metrics_layout.addWidget(self.recall_card)

        # Classes list (no separate tabs)
        classes_header_layout = QHBoxLayout()
        title = QLabel("🏷️ Danh sách 43 Classes")
        title.setFont(Fonts.heading(Typography.SIZE_LG))
        title.setStyleSheet(f"color: {Colors.TEXT_PRIMARY};")

        self.class_count_label = QLabel("0 classes")
        self.class_count_label.setFont(Fonts.body())
        self.class_count_label.setStyleSheet(f"""
            QLabel {{
                background-color: {Colors.SUCCESS};
                color: {Colors.TEXT_WHITE};
                padding: {Spacing.XS}px {Spacing.MD}px;
                border-radius: 15px;
                font-weight: {Typography.WEIGHT_SEMIBOLD};
            }}
        """)

        classes_header_layout.addWidget(title)
        classes_header_layout.addStretch()
        classes_header_layout.addWidget(self.class_count_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"""
            QScrollArea {{
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                background-color: {Colors.GRAY_50};
            }}
        """)

        container = QWidget()
        self.classes_layout = QGridLayout()
        self.classes_layout.setSpacing(Spacing.SM)
        container.setLayout(self.classes_layout)
        scroll.setWidget(container)

        # compose main layout
        main_layout.addWidget(header)
        main_layout.addWidget(info_group)
        main_layout.addLayout(metrics_layout)
        main_layout.addLayout(classes_header_layout)
        main_layout.addWidget(scroll)
        main_layout.addStretch()

        self.setLayout(main_layout)

    def load_statistics(self):
        """
        Load only classes (no results/confusion loading)
        """
        # Load classes from detector if available; otherwise load defaults
        try:
            if getattr(self.detector, "model", None) is not None and getattr(self.detector, "class_names", None):
                self.load_classes(self.detector.class_names)
            else:
                self.load_default_classes()
        except Exception as e:
            logger.exception("Error loading classes, using defaults: %s", e)
            self.load_default_classes()

    def load_classes(self, class_names):
        """Populate class grid from dict mapping id->name"""
        # Clear existing
        for i in reversed(range(self.classes_layout.count())):
            widget = self.classes_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        # Add as 3 columns
        try:
            # If class_names is a list, convert to dict
            if isinstance(class_names, (list, tuple)):
                class_names = {i: name for i, name in enumerate(class_names)}

            for class_id, class_name in class_names.items():
                # ensure integer index
                idx = int(class_id)
                card = ClassCard(idx, class_name)
                row = idx // 3
                col = idx % 3
                self.classes_layout.addWidget(card, row, col)
        except Exception as e:
            logger.exception("Failed to populate classes grid: %s", e)
            # fallback to defaults
            self.load_default_classes()
            return

        self.class_count_label.setText(f"{len(class_names)} classes")
        logger.info("Loaded %d classes", len(class_names))

    def load_default_classes(self):
        """Default GTSRB 43 classes (used if detector has no class_names)"""
        default_classes = {
            0: "Speed limit 20 km/h",
            1: "Speed limit 30 km/h",
            2: "Speed limit 50 km/h",
            3: "Speed limit 60 km/h",
            4: "Speed limit 70 km/h",
            5: "Speed limit 80 km/h",
            6: "End of speed limit 80 km/h",
            7: "Speed limit 100 km/h",
            8: "Speed limit 120 km/h",
            9: "No passing",
            10: "No passing for vehicles over 3.5 tons",
            11: "Right-of-way at intersection",
            12: "Priority road",
            13: "Yield",
            14: "Stop",
            15: "No vehicles",
            16: "Vehicles over 3.5 tons prohibited",
            17: "No entry",
            18: "General caution",
            19: "Dangerous curve to the left",
            20: "Dangerous curve to the right",
            21: "Double curve",
            22: "Bumpy road",
            23: "Slippery road",
            24: "Road narrows on the right",
            25: "Road work",
            26: "Traffic signals",
            27: "Pedestrians",
            28: "Children crossing",
            29: "Bicycles crossing",
            30: "Beware of ice/snow",
            31: "Wild animals crossing",
            32: "End of all speed and passing limits",
            33: "Turn right ahead",
            34: "Turn left ahead",
            35: "Ahead only",
            36: "Go straight or right",
            37: "Go straight or left",
            38: "Keep right",
            39: "Keep left",
            40: "Roundabout mandatory",
            41: "End of no passing",
            42: "End of no passing by vehicles over 3.5 tons"
        }
        self.load_classes(default_classes)
