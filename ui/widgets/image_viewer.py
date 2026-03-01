"""
Image Viewer Dialog
Improved zoom model: base_scale (fit) * user_scale (slider)
Allows upscaling so small images can fill viewport.
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QScrollArea, QFileDialog, QMessageBox,
    QSlider
)
from PyQt5.QtCore import Qt, QPoint, QSize
from PyQt5.QtGui import QPixmap, QImage, QCursor
import cv2
import numpy as np
from datetime import datetime
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from ui.styles import Colors, StyleSheets, Fonts


class ZoomableLabel(QLabel):
    """QLabel with separate base_scale and user_scale for robust zooming"""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.original_pixmap = None

        # base_scale: scale to fit viewport (computed by fit_to_window)
        # user_scale: user-controlled multiplier (slider)
        self.base_scale = 1.0
        self.user_scale = 1.0

        # Limits for user_scale (10%..2000% default)
        self.user_min = 0.1
        self.user_max = 20.0

        self.is_panning = False
        self.last_pan_point = QPoint()

        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet(f"""
            QLabel {{
                background-color: {Colors.BG_DARK};
                border: 2px solid {Colors.DARK_LIGHT};
            }}
        """)

    def set_pixmap(self, pixmap: QPixmap):
        """Set original pixmap and reset scales (but keep base until fit_to_window sets it)"""
        if pixmap is None or pixmap.isNull():
            self.original_pixmap = None
            self.clear()
            return

        self.original_pixmap = pixmap
        # reset to defaults, but base_scale will be computed by fit_to_window
        self.base_scale = 1.0
        self.user_scale = 1.0
        self.update_display()

    def effective_zoom(self):
        """Return effective zoom factor relative to original image (float)"""
        return self.base_scale * self.user_scale

    def update_display(self):
        """Scale original pixmap by effective_zoom and update widget size"""
        if self.original_pixmap is None or self.original_pixmap.isNull():
            self.clear()
            return

        eff = self.effective_zoom()
        orig_w = self.original_pixmap.width()
        orig_h = self.original_pixmap.height()

        if orig_w <= 0 or orig_h <= 0:
            self.clear()
            return

        new_w = max(1, int(orig_w * eff))
        new_h = max(1, int(orig_h * eff))

        try:
            scaled_pixmap = self.original_pixmap.scaled(
                new_w, new_h,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
        except Exception:
            scaled_pixmap = self.original_pixmap

        if scaled_pixmap is None or scaled_pixmap.isNull():
            self.clear()
            return

        self.setPixmap(scaled_pixmap)
        # Make label size equal to pixmap size so scrollbars behave correctly
        self.setFixedSize(scaled_pixmap.size())

    def zoom_user_in(self, factor=1.2):
        """Increase user_scale (slider-driven zoom), clamped to user_max"""
        self.user_scale = min(self.user_scale * factor, self.user_max)
        self.update_display()

    def zoom_user_out(self, factor=1.2):
        self.user_scale = max(self.user_scale / factor, self.user_min)
        self.update_display()

    def reset_zoom(self):
        self.user_scale = 1.0
        self.update_display()

    def fit_to_window(self, window_size: QSize):
        """
        Compute base_scale so image (when user_scale==1.0) fits into window_size.
        Allow base_scale to be >1.0 (upscaling) if image is smaller than viewport.
        """
        if self.original_pixmap is None or self.original_pixmap.isNull():
            return

        img_w = self.original_pixmap.width()
        img_h = self.original_pixmap.height()
        if img_w <= 0 or img_h <= 0:
            return

        scale_w = window_size.width() / img_w
        scale_h = window_size.height() / img_h
        desired_base = min(scale_w, scale_h)

        # set base_scale to desired_base but clamp it to reasonable float (not necessary to clamp up)
        self.base_scale = max(0.0001, desired_base)
        # reset user_scale to 1.0 on fit (so slider starts from 100%)
        self.user_scale = 1.0

        # Ensure user bounds are reasonable if base_scale is huge or tiny (optional)
        # we keep user_min/user_max unchanged; user_scale remains in [user_min, user_max]
        self.update_display()

    def wheelEvent(self, event):
        if event.angleDelta().y() > 0:
            self.zoom_user_in(1.1)
        else:
            self.zoom_user_out(1.1)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_panning = True
            self.last_pan_point = event.pos()
            self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if self.is_panning:
            # Calculate delta movement
            delta = event.pos() - self.last_pan_point
            self.last_pan_point = event.pos()
            
            # Find QScrollArea parent
            scroll_area = None
            parent = self.parent()
            
            # Search up the parent chain for QScrollArea
            while parent is not None:
                if parent.__class__.__name__ == 'QScrollArea':
                    scroll_area = parent
                    break
                parent = parent.parent()
            
            if scroll_area:
                # Move scrollbars in opposite direction of mouse movement
                h_bar = scroll_area.horizontalScrollBar()
                v_bar = scroll_area.verticalScrollBar()
                
                h_bar.setValue(h_bar.value() - delta.x())
                v_bar.setValue(v_bar.value() - delta.y())

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_panning = False
            self.setCursor(Qt.ArrowCursor)


class ImageViewerDialog(QDialog):
    """Dialog using ZoomableLabel with base/user scale split"""

    def __init__(self, image, title="Image Viewer", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(900, 700)

        try:
            self.pixmap = self._coerce_to_pixmap(image)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Không thể mở ảnh: {e}")
            raise

        self.image_array = None
        if isinstance(image, np.ndarray):
            self.image_array = image

        self.setup_ui()
        self.apply_styles()

        # Set pixmap and compute fitting based on viewport
        self.image_label.set_pixmap(self.pixmap)
        # compute viewport size (if not yet available, fallback to default)
        viewport_size = self.scroll_area.viewport().size()
        if viewport_size.width() <= 10 or viewport_size.height() <= 10:
            # fallback to dialog approximate area minus toolbars
            viewport_size = QSize(self.width() - 80, self.height() - 200)
        self.image_label.fit_to_window(viewport_size)
        self.sync_slider()
        self.update_info()

    def _coerce_to_pixmap(self, image):
        from PIL import Image

        if isinstance(image, QPixmap):
            return image
        if isinstance(image, np.ndarray):
            return self.numpy_to_pixmap(image)
        try:
            if isinstance(image, Image.Image):
                arr = np.array(image.convert("RGB"))[:, :, ::-1]  # RGB -> BGR
                return self.numpy_to_pixmap(arr)
        except Exception:
            pass
        if isinstance(image, str):
            if not os.path.exists(image):
                raise FileNotFoundError(f"File not found: {image}")
            arr = cv2.imdecode(np.fromfile(image, dtype=np.uint8), cv2.IMREAD_COLOR)
            if arr is None:
                arr = cv2.imread(image)
            if arr is None:
                raise ValueError("Không thể đọc file ảnh (format unsupported)")
            return self.numpy_to_pixmap(arr)
        raise ValueError("Image must be a file path, numpy array, QPixmap, or PIL.Image")

    def setup_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # Toolbar
        toolbar_layout = QHBoxLayout()
        self.btn_zoom_in = QPushButton("🔍 Zoom In")
        self.btn_zoom_in.setMinimumHeight(35)
        self.btn_zoom_in.clicked.connect(self.on_btn_zoom_in)

        self.btn_zoom_out = QPushButton("🔍 Zoom Out")
        self.btn_zoom_out.setMinimumHeight(35)
        self.btn_zoom_out.clicked.connect(self.on_btn_zoom_out)

        self.btn_reset_zoom = QPushButton("↺ Reset")
        self.btn_reset_zoom.setMinimumHeight(35)
        self.btn_reset_zoom.clicked.connect(self.on_btn_reset)

        self.btn_fit = QPushButton("⛶ Fit")
        self.btn_fit.setMinimumHeight(35)
        self.btn_fit.clicked.connect(self.on_btn_fit)

        # Slider controls user_scale (10%..2000%)
        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setMinimum(10)    # 10% user_scale
        self.zoom_slider.setMaximum(2000)  # 2000% user_scale
        self.zoom_slider.setValue(100)     # 100% user_scale => user_scale=1.0
        self.zoom_slider.setMaximumWidth(260)
        self.zoom_slider.valueChanged.connect(self.on_slider_changed)

        self.zoom_label = QLabel("100%")
        self.zoom_label.setMinimumWidth(60)
        self.zoom_label.setAlignment(Qt.AlignCenter)
        self.zoom_label.setFont(Fonts.body(size=11, bold=True))

        toolbar_layout.addWidget(self.btn_zoom_in)
        toolbar_layout.addWidget(self.btn_zoom_out)
        toolbar_layout.addWidget(self.btn_reset_zoom)
        toolbar_layout.addWidget(self.btn_fit)
        toolbar_layout.addWidget(QLabel("Zoom (user %):"))
        toolbar_layout.addWidget(self.zoom_slider)
        toolbar_layout.addWidget(self.zoom_label)
        toolbar_layout.addStretch()

        # Image display area
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(False)
        self.scroll_area.setAlignment(Qt.AlignCenter)
        self.scroll_area.setMinimumHeight(500)

        self.image_label = ZoomableLabel()
        self.scroll_area.setWidget(self.image_label)

        # Info area
        info_layout = QHBoxLayout()
        self.info_label = QLabel("Image info")
        self.info_label.setFont(Fonts.body(size=11))
        self.info_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        info_layout.addWidget(self.info_label)
        info_layout.addStretch()

        # Buttons bottom
        button_layout = QHBoxLayout()
        self.btn_save = QPushButton("💾 Lưu ảnh")
        self.btn_save.setMinimumHeight(40)
        self.btn_save.setMinimumWidth(120)
        self.btn_save.clicked.connect(self.save_image)

        self.btn_copy = QPushButton("📋 Copy")
        self.btn_copy.setMinimumHeight(40)
        self.btn_copy.clicked.connect(self.copy_to_clipboard)

        self.btn_close = QPushButton("✖️ Đóng")
        self.btn_close.setMinimumHeight(40)
        self.btn_close.setMinimumWidth(120)
        self.btn_close.clicked.connect(self.close)

        button_layout.addWidget(self.btn_save)
        button_layout.addWidget(self.btn_copy)
        button_layout.addStretch()
        button_layout.addWidget(self.btn_close)

        main_layout.addLayout(toolbar_layout)
        main_layout.addWidget(self.scroll_area)
        main_layout.addLayout(info_layout)
        main_layout.addLayout(button_layout)

        self.setLayout(main_layout)

    def apply_styles(self):
        self.setStyleSheet(f"QDialog {{ background-color: {Colors.WHITE}; }}")
        # Safe apply styles
        try:
            self.btn_zoom_in.setStyleSheet(StyleSheets.button_info(35))
            self.btn_zoom_out.setStyleSheet(StyleSheets.button_info(35))
            self.btn_reset_zoom.setStyleSheet(StyleSheets.button_info(35))
            self.btn_fit.setStyleSheet(StyleSheets.button_info(35))
            self.btn_copy.setStyleSheet(StyleSheets.button_info(40))
        except Exception:
            self.btn_zoom_in.setStyleSheet(StyleSheets.button_primary(35))
            self.btn_zoom_out.setStyleSheet(StyleSheets.button_primary(35))
            self.btn_reset_zoom.setStyleSheet(StyleSheets.button_primary(35))
            self.btn_fit.setStyleSheet(StyleSheets.button_primary(35))
            self.btn_copy.setStyleSheet(StyleSheets.button_primary(40))

        self.btn_save.setStyleSheet(StyleSheets.button_primary(40))
        self.btn_close.setStyleSheet(StyleSheets.button_danger(40))
        self.zoom_slider.setStyleSheet(StyleSheets.slider())

        self.scroll_area.setStyleSheet(f"""
            QScrollArea {{
                border: 2px solid {Colors.LIGHT};
                border-radius: 8px;
                background-color: {Colors.BG_DARK};
            }}
        """)

    # ---------- Controls / events ----------
    def on_btn_zoom_in(self):
        self.image_label.zoom_user_in(1.2)
        self.sync_slider_to_user()
        self.update_info()

    def on_btn_zoom_out(self):
        self.image_label.zoom_user_out(1.2)
        self.sync_slider_to_user()
        self.update_info()

    def on_btn_reset(self):
        self.image_label.user_scale = 1.0
        self.image_label.update_display()
        self.sync_slider_to_user()
        self.update_info()

    def on_btn_fit(self):
        # compute viewport size and fit
        viewport = self.scroll_area.viewport().size()
        if viewport.width() <= 10 or viewport.height() <= 10:
            viewport = QSize(self.width() - 80, self.height() - 200)
        self.image_label.fit_to_window(viewport)
        self.sync_slider_to_user()
        self.update_info()

    def on_slider_changed(self, value):
        # slider value represents user_scale percent
        user = max(0.01, value / 100.0)
        # clamp to label's bounds
        user = min(max(user, self.image_label.user_min), self.image_label.user_max)
        self.image_label.user_scale = user
        self.image_label.update_display()
        # display effective zoom = base * user
        effective = self.image_label.effective_zoom() * 100.0
        self.zoom_label.setText(f"{value}% (eff {effective:.0f}%)")
        self.update_info()

    def sync_slider_to_user(self):
        """Set slider position according to current user_scale"""
        val = int(self.image_label.user_scale * 100)
        val = max(self.zoom_slider.minimum(), min(val, self.zoom_slider.maximum()))
        self.zoom_slider.blockSignals(True)
        self.zoom_slider.setValue(val)
        effective = self.image_label.effective_zoom() * 100.0
        self.zoom_label.setText(f"{val}% (eff {effective:.0f}%)")
        self.zoom_slider.blockSignals(False)

    def sync_slider(self):
        """Initial sync after load: slider shows user_scale"""
        self.sync_slider_to_user()

    def update_info(self):
        if not hasattr(self, "pixmap") or self.pixmap is None:
            self.info_label.setText("No image")
            return
        width = self.pixmap.width()
        height = self.pixmap.height()
        eff = self.image_label.effective_zoom() * 100.0
        user_pct = self.image_label.user_scale * 100.0
        info_text = f"📐 Orig: {width}×{height}px  |  Effective Zoom: {eff:.0f}%  |  User: {user_pct:.0f}%"
        self.info_label.setText(info_text)

    # ---------- Save / clipboard ----------
    def save_image(self):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        default_name = f"traffic_sign_{timestamp}.jpg"
        file_path, _ = QFileDialog.getSaveFileName(self, "Lưu ảnh", default_name, "Images (*.jpg *.jpeg *.png *.bmp)")
        if file_path:
            try:
                self.pixmap.save(file_path)
                QMessageBox.information(self, "Thành công", f"Đã lưu ảnh:\n{file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể lưu ảnh:\n{str(e)}")

    def copy_to_clipboard(self):
        from PyQt5.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setPixmap(self.pixmap)
        QMessageBox.information(self, "Thành công", "Đã copy ảnh vào clipboard!")

    @staticmethod
    def numpy_to_pixmap(image: np.ndarray) -> QPixmap:
        if image is None:
            raise ValueError("Empty image array")
        if image.dtype != np.uint8:
            image = (np.clip(image, 0, 255)).astype(np.uint8)
        if image.ndim == 3 and image.shape[2] == 3:
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        elif image.ndim == 2:
            image_rgb = image
        else:
            raise ValueError("Unsupported image shape for conversion")
        h, w = image_rgb.shape[:2]
        if image_rgb.ndim == 3:
            bytes_per_line = 3 * w
            if not image_rgb.flags['C_CONTIGUOUS']:
                image_rgb = np.ascontiguousarray(image_rgb)
            qt_image = QImage(image_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
        else:
            if not image_rgb.flags['C_CONTIGUOUS']:
                image_rgb = np.ascontiguousarray(image_rgb)
            bytes_per_line = w
            qt_image = QImage(image_rgb.data, w, h, bytes_per_line, QImage.Format_Grayscale8)
        return QPixmap.fromImage(qt_image)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Plus, Qt.Key_Equal):
            self.on_btn_zoom_in()
        elif event.key() == Qt.Key_Minus:
            self.on_btn_zoom_out()
        elif event.key() == Qt.Key_0:
            self.on_btn_reset()
        elif event.key() == Qt.Key_F:
            self.on_btn_fit()
        elif event.key() == Qt.Key_S and event.modifiers() == Qt.ControlModifier:
            self.save_image()
        elif event.key() == Qt.Key_Escape:
            self.close()
        super().keyPressEvent(event)


class SimpleImageViewer(QDialog):
    """Simplified viewer (keeps previous behavior)"""

    def __init__(self, image, title="Image", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(800, 600)

        if isinstance(image, np.ndarray):
            self.pixmap = ImageViewerDialog.numpy_to_pixmap(image)
        elif isinstance(image, QPixmap):
            self.pixmap = image
        elif isinstance(image, str):
            arr = cv2.imdecode(np.fromfile(image, dtype=np.uint8), cv2.IMREAD_COLOR)
            if arr is None:
                arr = cv2.imread(image)
            if arr is None:
                QMessageBox.critical(self, "Lỗi", f"Không thể đọc file: {image}")
                self.pixmap = QPixmap()
            else:
                self.pixmap = ImageViewerDialog.numpy_to_pixmap(arr)
        else:
            try:
                self.pixmap = ImageViewerDialog._coerce_to_pixmap(self, image)
            except Exception:
                self.pixmap = QPixmap()

        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet(f"""
            QLabel {{
                background-color: {Colors.BG_DARK};
                border: 2px solid {Colors.DARK_LIGHT};
                border-radius: 8px;
            }}
        """)
        if not self.pixmap.isNull():
            scaled_pixmap = self.pixmap.scaled(750, 500, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.image_label.setPixmap(scaled_pixmap)
        else:
            self.image_label.setText("No image")

        button_layout = QHBoxLayout()
        btn_save = QPushButton("💾 Lưu ảnh")
        btn_save.setMinimumHeight(40)
        btn_save.setStyleSheet(StyleSheets.button_primary())
        btn_save.clicked.connect(self.save_image)

        btn_close = QPushButton("✖️ Đóng")
        btn_close.setMinimumHeight(40)
        btn_close.setStyleSheet(StyleSheets.button_danger())
        btn_close.clicked.connect(self.close)

        button_layout.addWidget(btn_save)
        button_layout.addStretch()
        button_layout.addWidget(btn_close)

        layout.addWidget(self.image_label)
        layout.addLayout(button_layout)
        self.setLayout(layout)

    def save_image(self):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        default_name = f"image_{timestamp}.jpg"
        file_path, _ = QFileDialog.getSaveFileName(self, "Lưu ảnh", default_name, "Images (*.jpg *.jpeg *.png)")
        if file_path and not self.pixmap.isNull():
            self.pixmap.save(file_path)
            QMessageBox.information(self, "Thành công", "Đã lưu ảnh!")
