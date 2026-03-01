"""
Accuracy Dialog - Form to input TP/FP/FN and calculate metrics
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QSpinBox, QPushButton, QGroupBox, QGridLayout,
    QFileDialog, QMessageBox
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from ui.styles import Colors, Fonts, Typography, Spacing, StyleSheets

import logging
logger = logging.getLogger(__name__)


class AccuracyDialog(QDialog):
    """Dialog for calculating accuracy metrics from TP/FP/FN input"""
    
    def __init__(self, parent=None, initial_values=None):
        super().__init__(parent)
        self.setWindowTitle("Tinh Do Chinh Xac")
        self.setMinimumWidth(450)
        self.setModal(True)
        
        # Initial values
        self.tp = initial_values.get('tp', 0) if initial_values else 0
        self.fp = initial_values.get('fp', 0) if initial_values else 0
        self.fn = initial_values.get('fn', 0) if initial_values else 0
        
        self.setup_ui()
        self.calculate_metrics()
    
    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(Spacing.MD)
        layout.setContentsMargins(Spacing.LG, Spacing.LG, Spacing.LG, Spacing.LG)
        
        # Title
        title = QLabel("Tinh Do Chinh Xac")
        title.setFont(Fonts.heading(Typography.SIZE_XL))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(f"color: {Colors.PRIMARY}; font-weight: bold;")
        layout.addWidget(title)
        
        # Instructions
        instructions = QLabel(
            "Nhap so lieu sau khi kiem tra ket qua detection:\n"
            "- TP (True Positive): So bien bao phat hien DUNG\n"
            "- FP (False Positive): So bien bao phat hien SAI (nham)\n"
            "- FN (False Negative): So bien bao BO SOT (khong phat hien)"
        )
        instructions.setFont(Fonts.body())
        instructions.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; padding: 10px;")
        instructions.setWordWrap(True)
        layout.addWidget(instructions)
        
        # Input group
        input_group = QGroupBox("Nhap So Lieu")
        input_group.setStyleSheet(StyleSheets.groupbox())
        input_layout = QGridLayout()
        input_layout.setSpacing(Spacing.MD)
        
        # TP input
        tp_label = QLabel("True Positive (TP):")
        tp_label.setFont(Fonts.body())
        self.tp_spin = QSpinBox()
        self.tp_spin.setRange(0, 10000)
        self.tp_spin.setValue(self.tp)
        self.tp_spin.setMinimumHeight(40)
        self.tp_spin.setStyleSheet(self._spin_style(Colors.SUCCESS))
        self.tp_spin.valueChanged.connect(self.calculate_metrics)
        
        # FP input
        fp_label = QLabel("False Positive (FP):")
        fp_label.setFont(Fonts.body())
        self.fp_spin = QSpinBox()
        self.fp_spin.setRange(0, 10000)
        self.fp_spin.setValue(self.fp)
        self.fp_spin.setMinimumHeight(40)
        self.fp_spin.setStyleSheet(self._spin_style(Colors.DANGER))
        self.fp_spin.valueChanged.connect(self.calculate_metrics)
        
        # FN input
        fn_label = QLabel("False Negative (FN):")
        fn_label.setFont(Fonts.body())
        self.fn_spin = QSpinBox()
        self.fn_spin.setRange(0, 10000)
        self.fn_spin.setValue(self.fn)
        self.fn_spin.setMinimumHeight(40)
        self.fn_spin.setStyleSheet(self._spin_style(Colors.WARNING))
        self.fn_spin.valueChanged.connect(self.calculate_metrics)
        
        input_layout.addWidget(tp_label, 0, 0)
        input_layout.addWidget(self.tp_spin, 0, 1)
        input_layout.addWidget(fp_label, 1, 0)
        input_layout.addWidget(self.fp_spin, 1, 1)
        input_layout.addWidget(fn_label, 2, 0)
        input_layout.addWidget(self.fn_spin, 2, 1)
        
        input_group.setLayout(input_layout)
        layout.addWidget(input_group)
        
        # Results group
        results_group = QGroupBox("Ket Qua")
        results_group.setStyleSheet(StyleSheets.groupbox())
        results_layout = QGridLayout()
        results_layout.setSpacing(Spacing.SM)
        
        # Precision
        self.precision_label = QLabel("Precision: --")
        self.precision_label.setFont(Fonts.heading(Typography.SIZE_LG))
        self.precision_label.setStyleSheet(f"color: {Colors.PRIMARY};")
        
        # Recall
        self.recall_label = QLabel("Recall: --")
        self.recall_label.setFont(Fonts.heading(Typography.SIZE_LG))
        self.recall_label.setStyleSheet(f"color: {Colors.SUCCESS};")
        
        # F1-Score
        self.f1_label = QLabel("F1-Score: --")
        self.f1_label.setFont(Fonts.heading(Typography.SIZE_LG))
        self.f1_label.setStyleSheet(f"color: {Colors.INFO};")
        
        # Accuracy
        self.accuracy_label = QLabel("Accuracy: --")
        self.accuracy_label.setFont(Fonts.heading(Typography.SIZE_LG))
        self.accuracy_label.setStyleSheet(f"color: {Colors.WARNING};")
        
        results_layout.addWidget(self.precision_label, 0, 0)
        results_layout.addWidget(self.recall_label, 0, 1)
        results_layout.addWidget(self.f1_label, 1, 0)
        results_layout.addWidget(self.accuracy_label, 1, 1)
        
        results_group.setLayout(results_layout)
        layout.addWidget(results_group)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.setSpacing(Spacing.SM)
        
        self.export_btn = QPushButton("Xuat CSV")
        self.export_btn.setMinimumHeight(45)
        self.export_btn.setStyleSheet(StyleSheets.button_success(45))
        self.export_btn.clicked.connect(self.export_report)
        
        self.close_btn = QPushButton("Dong")
        self.close_btn.setMinimumHeight(45)
        self.close_btn.setStyleSheet(StyleSheets.button_secondary(45))
        self.close_btn.clicked.connect(self.close)
        
        button_layout.addWidget(self.export_btn)
        button_layout.addWidget(self.close_btn)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def _spin_style(self, color):
        return f"""
            QSpinBox {{
                padding: 8px 12px;
                border: 2px solid {color};
                border-radius: 6px;
                background-color: white;
                font-size: 14px;
                font-weight: bold;
            }}
            QSpinBox:focus {{
                border: 2px solid {Colors.PRIMARY};
            }}
        """
    
    def calculate_metrics(self):
        """Calculate and display metrics"""
        tp = self.tp_spin.value()
        fp = self.fp_spin.value()
        fn = self.fn_spin.value()
        
        # Calculate metrics
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        accuracy = tp / (tp + fp + fn) if (tp + fp + fn) > 0 else 0
        
        # Update labels
        self.precision_label.setText(f"Precision: {precision:.2%}")
        self.recall_label.setText(f"Recall: {recall:.2%}")
        self.f1_label.setText(f"F1-Score: {f1:.2%}")
        self.accuracy_label.setText(f"Accuracy: {accuracy:.2%}")
        
        # Store values
        self.results = {
            'tp': tp,
            'fp': fp,
            'fn': fn,
            'precision': precision,
            'recall': recall,
            'f1': f1,
            'accuracy': accuracy
        }
    
    def export_report(self):
        """Export accuracy report to CSV"""
        from core.report_exporter import export_accuracy_report
        
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Luu Bao Cao",
            "accuracy_report.csv",
            "CSV Files (*.csv)"
        )
        
        if filepath:
            tp = self.tp_spin.value()
            fp = self.fp_spin.value()
            fn = self.fn_spin.value()
            
            if export_accuracy_report(tp, fp, fn, filepath):
                QMessageBox.information(
                    self,
                    "Thanh Cong",
                    f"Da xuat bao cao tai:\n{filepath}"
                )
            else:
                QMessageBox.warning(
                    self,
                    "Loi",
                    "Khong the xuat bao cao!"
                )
    
    def get_results(self):
        """Get calculated results"""
        return self.results
