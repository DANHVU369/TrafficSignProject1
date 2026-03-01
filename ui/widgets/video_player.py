"""
Video Player Widget - Phát video với detection overlay thời gian thực
Có tracking chống trùng lặp và phân loại biển
"""

import cv2
import logging
import time
from pathlib import Path
from collections import defaultdict

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QSlider, QGroupBox, QFileDialog,
    QMessageBox, QProgressBar, QTableWidget, QTableWidgetItem,
    QHeaderView
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QImage, QPixmap

from ui.styles import Colors, Fonts, Typography, Spacing, StyleSheets

logger = logging.getLogger(__name__)


class SimpleTracker:
    """Tracker đơn giản để chống đếm trùng biển báo
    
    Logic: Nếu một biển xuất hiện ở vị trí tương tự trong nhiều frame liên tiếp,
    chỉ đếm là 1 biển. Khi biển biến mất khỏi khung hình >= N frames, đếm lại.
    """
    
    def __init__(self, iou_threshold=0.3, memory_frames=30):
        self.iou_threshold = iou_threshold
        self.memory_frames = memory_frames  # Số frames nhớ biển đã phát hiện
        
        # {class_name: [(bbox, last_seen_frame), ...]}
        self.tracked_objects = defaultdict(list)
        self.current_frame = 0
        
        # Thống kê: {class_name: count}
        self.unique_signs = defaultdict(int)
        
    def reset(self):
        """Reset tracker"""
        self.tracked_objects = defaultdict(list)
        self.current_frame = 0
        self.unique_signs = defaultdict(int)
    
    def _calculate_iou(self, box1, box2):
        """Tính IoU giữa 2 bounding box"""
        x1_1, y1_1, x2_1, y2_1 = box1
        x1_2, y1_2, x2_2, y2_2 = box2
        
        # Intersection
        x1_i = max(x1_1, x1_2)
        y1_i = max(y1_1, y1_2)
        x2_i = min(x2_1, x2_2)
        y2_i = min(y2_1, y2_2)
        
        if x2_i <= x1_i or y2_i <= y1_i:
            return 0.0
        
        intersection = (x2_i - x1_i) * (y2_i - y1_i)
        
        # Union
        area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
        area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0
    
    def update(self, detections, frame_num):
        """Cập nhật tracker với detections mới
        
        Returns: Số biển MỚI phát hiện trong frame này (unique)
        """
        self.current_frame = frame_num
        new_unique_count = 0
        
        # Xóa các object đã cũ
        for class_name in list(self.tracked_objects.keys()):
            self.tracked_objects[class_name] = [
                (bbox, last_seen) 
                for bbox, last_seen in self.tracked_objects[class_name]
                if frame_num - last_seen < self.memory_frames
            ]
        
        for det in detections:
            class_name = det.get('class', 'unknown')
            bbox = det.get('bbox', [0, 0, 0, 0])
            
            # Kiểm tra xem biển này đã được track chưa
            is_new = True
            updated_idx = -1
            
            for idx, (tracked_bbox, _) in enumerate(self.tracked_objects[class_name]):
                iou = self._calculate_iou(bbox, tracked_bbox)
                if iou > self.iou_threshold:
                    # Biển này đã được track, chỉ cập nhật last_seen
                    is_new = False
                    updated_idx = idx
                    break
            
            if is_new:
                # Biển mới, thêm vào tracker và đếm unique
                self.tracked_objects[class_name].append((bbox, frame_num))
                self.unique_signs[class_name] += 1
                new_unique_count += 1
            else:
                # Cập nhật position và last_seen
                self.tracked_objects[class_name][updated_idx] = (bbox, frame_num)
        
        return new_unique_count
    
    def get_summary(self):
        """Lấy tổng kết unique signs"""
        return dict(self.unique_signs)
    
    def get_total_unique(self):
        """Tổng số biển unique"""
        return sum(self.unique_signs.values())


def detect_with_tiling(frame, detector, tile_size=640, overlap=0.2, conf_threshold=0.35):
    """
    Detect bằng cách chia nhỏ frame thành các tiles
    Giúp phát hiện biển nhỏ/xa trong video thực tế
    
    Args:
        frame: Frame gốc (BGR)
        detector: TrafficSignDetector
        tile_size: Kích thước mỗi tile (px)
        overlap: Tỉ lệ chồng lấn giữa các tiles (0-1)
        conf_threshold: Ngưỡng confidence
        
    Returns:
        all_detections: List các detection
        annotated_frame: Frame đã vẽ boxes
    """
    import numpy as np
    
    h, w = frame.shape[:2]
    step = int(tile_size * (1 - overlap))
    
    all_detections = []
    
    # Nếu frame nhỏ hơn tile_size, detect trực tiếp
    if h <= tile_size and w <= tile_size:
        dets, annotated, _ = detector.detect(frame, conf_threshold=conf_threshold, iou_threshold=0.45)
        return dets, annotated
    
    # Quét qua các tiles
    for y in range(0, max(h - tile_size + 1, 1), step):
        for x in range(0, max(w - tile_size + 1, 1), step):
            # Đảm bảo không vượt quá giới hạn
            y_end = min(y + tile_size, h)
            x_end = min(x + tile_size, w)
            y_start = y_end - tile_size if y_end - y < tile_size else y
            x_start = x_end - tile_size if x_end - x < tile_size else x
            
            # Cắt tile
            tile = frame[y_start:y_end, x_start:x_end]
            
            # Skip nếu tile quá nhỏ
            if tile.shape[0] < 100 or tile.shape[1] < 100:
                continue
            
            # Detect trên tile
            dets, _, _ = detector.detect(tile, conf_threshold=conf_threshold, iou_threshold=0.45)
            
            # Chuyển tọn độ bbox về frame gốc
            for det in dets:
                bbox = det['bbox']
                det['bbox'] = [
                    bbox[0] + x_start, bbox[1] + y_start,
                    bbox[2] + x_start, bbox[3] + y_start
                ]
                all_detections.append(det)
    
    # NMS để loại bỏ các detection trùng lặp
    final_detections = _apply_nms_to_detections(all_detections, iou_threshold=0.5)
    
    # Vẽ boxes lên frame gốc
    annotated = frame.copy()
    for det in final_detections:
        bbox = det['bbox']
        class_name = det.get('class', 'unknown')
        conf = det.get('confidence', 0)
        
        x1, y1, x2, y2 = [int(v) for v in bbox]
        
        # Vẽ box
        cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 0), 2)
        
        # Vẽ label
        label = f"{class_name} {conf:.2f}"
        label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        cv2.rectangle(annotated, (x1, y1 - label_size[1] - 5), 
                     (x1 + label_size[0], y1), (0, 255, 0), -1)
        cv2.putText(annotated, label, (x1, y1 - 5),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    
    return final_detections, annotated


def _apply_nms_to_detections(detections, iou_threshold=0.5):
    """
    Áp dụng NMS để loại bỏ detections trùng lặp
    """
    if not detections:
        return []
    
    # Group theo class
    class_groups = {}
    for det in detections:
        cls = det.get('class', 'unknown')
        if cls not in class_groups:
            class_groups[cls] = []
        class_groups[cls].append(det)
    
    final = []
    
    for cls, dets in class_groups.items():
        # Sắp xếp theo confidence giảm dần
        dets = sorted(dets, key=lambda x: x.get('confidence', 0), reverse=True)
        
        keep = []
        while dets:
            best = dets.pop(0)
            keep.append(best)
            
            # Loại bỏ các detection có IoU cao với best
            remaining = []
            for det in dets:
                iou = _calculate_iou(best['bbox'], det['bbox'])
                if iou < iou_threshold:
                    remaining.append(det)
            dets = remaining
        
        final.extend(keep)
    
    return final


def _calculate_iou(box1, box2):
    """Tính IoU giữa 2 boxes"""
    x1_1, y1_1, x2_1, y2_1 = box1
    x1_2, y1_2, x2_2, y2_2 = box2
    
    x1_i = max(x1_1, x1_2)
    y1_i = max(y1_1, y1_2)
    x2_i = min(x2_1, x2_2)
    y2_i = min(y2_1, y2_2)
    
    if x2_i <= x1_i or y2_i <= y1_i:
        return 0.0
    
    intersection = (x2_i - x1_i) * (y2_i - y1_i)
    area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
    area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
    union = area1 + area2 - intersection
    
    return intersection / union if union > 0 else 0


class VideoPlayerWidget(QWidget):
    """Widget phat video voi detection overlay va tracking"""
    
    frame_processed = pyqtSignal(int, int, list)
    video_finished = pyqtSignal(dict)
    realtime_update = pyqtSignal(dict)  # Signal cap nhat realtime khi detect
    video_loaded = pyqtSignal(str)  # Signal khi load video moi
    
    def __init__(self, detector, parent=None):
        super().__init__(parent)
        self.detector = detector
        self.cap = None
        self.timer = QTimer()
        self.timer.timeout.connect(self._process_frame)
        
        self.video_path = None
        self.is_playing = False
        self.current_frame = 0
        self.total_frames = 0
        self.fps = 30
        self.confidence = 0.55
        
        self.tracker = SimpleTracker(iou_threshold=0.3, memory_frames=30)
        
        # Tiling cho video lớn - TẮT mặc định vì gây lag
        # Bật nếu cần detect biển nhỏ/xa (chấp nhận chậm hơn)
        self.use_tiling = False  # TẮT mặc định
        self.tiling_threshold = 1200  # Chỉ dùng cho video rất lớn
        
        # Stats
        self.raw_detection_count = 0  # Tong detections (raw, co trung)
        self.all_confidences = []  # Luu tat ca confidence de tinh avg/min/max
        self.video_start_time = None  # Thoi gian bat dau de tinh detection rate
        
        # Pan/zoom state
        self.pan_offset_x = 0
        self.pan_offset_y = 0
        self.is_panning = False
        self.last_mouse_pos = None
        self.current_frame_pixmap = None  # Luu frame hien tai de pan
        
        self.setup_ui()
    
    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(Spacing.MD)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Hien thi video - CO THE RESIZE VA PAN
        self.video_label = QLabel("Chon video de bat dau")
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setMinimumSize(400, 300)
        self.video_label.setScaledContents(False)
        self.video_label.setMouseTracking(True)  # Track mouse
        self.video_label.setCursor(Qt.OpenHandCursor)  # Hand cursor
        self.video_label.setStyleSheet(f"""
            QLabel {{
                background-color: {Colors.GRAY_900};
                color: {Colors.GRAY_400};
                border-radius: 8px;
                font-size: 16px;
            }}
        """)
        
        # Enable mouse events on video_label
        self.video_label.mousePressEvent = self._on_video_mouse_press
        self.video_label.mouseMoveEvent = self._on_video_mouse_move
        self.video_label.mouseReleaseEvent = self._on_video_mouse_release
        self.video_label.wheelEvent = self._on_video_wheel
        self.video_label.mouseDoubleClickEvent = self._on_video_double_click
        
        layout.addWidget(self.video_label, 1)  # Stretch factor = 1
        
        # Thanh thông tin
        info_layout = QHBoxLayout()
        info_layout.setSpacing(Spacing.MD)
        
        self.frame_label = QLabel("Frame: 0/0")
        self.frame_label.setFont(Fonts.body())
        self.frame_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        
        self.fps_label = QLabel("FPS: --")
        self.fps_label.setFont(Fonts.body())
        self.fps_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        
        self.detection_label = QLabel("Biển unique: 0")
        self.detection_label.setFont(Fonts.body())
        self.detection_label.setStyleSheet(f"color: {Colors.SUCCESS}; font-weight: bold;")
        
        info_layout.addWidget(self.frame_label)
        info_layout.addWidget(self.fps_label)
        info_layout.addWidget(self.detection_label)
        info_layout.addStretch()
        layout.addLayout(info_layout)
        
        # === ZOOM CONTROLS ===
        zoom_layout = QHBoxLayout()
        zoom_layout.setSpacing(Spacing.SM)
        
        zoom_label = QLabel("Zoom:")
        zoom_label.setFont(Fonts.body())
        
        self.zoom_out_btn = QPushButton("-")
        self.zoom_out_btn.setFixedSize(30, 30)
        self.zoom_out_btn.clicked.connect(self.zoom_out)
        
        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setMinimum(50)
        self.zoom_slider.setMaximum(200)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setFixedWidth(150)
        self.zoom_slider.valueChanged.connect(self.on_zoom_changed)
        
        self.zoom_value_label = QLabel("100%")
        self.zoom_value_label.setFixedWidth(45)
        
        self.zoom_in_btn = QPushButton("+")
        self.zoom_in_btn.setFixedSize(30, 30)
        self.zoom_in_btn.clicked.connect(self.zoom_in)
        
        zoom_layout.addWidget(zoom_label)
        zoom_layout.addWidget(self.zoom_out_btn)
        zoom_layout.addWidget(self.zoom_slider)
        zoom_layout.addWidget(self.zoom_value_label)
        zoom_layout.addWidget(self.zoom_in_btn)
        zoom_layout.addStretch()
        layout.addLayout(zoom_layout)
        
        # Zoom scale factor
        self.zoom_scale = 1.0
        
        # Thanh tiến trình
        self.progress_slider = QSlider(Qt.Horizontal)
        self.progress_slider.setMinimum(0)
        self.progress_slider.setMaximum(100)
        self.progress_slider.setValue(0)
        self.progress_slider.setStyleSheet(StyleSheets.slider())
        self.progress_slider.sliderPressed.connect(self._on_slider_pressed)
        self.progress_slider.sliderReleased.connect(self._on_slider_released)
        layout.addWidget(self.progress_slider)
        
        # Điều khiển
        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(Spacing.SM)
        
        self.open_btn = QPushButton("Mở Video")
        self.open_btn.setMinimumHeight(40)
        self.open_btn.setStyleSheet(StyleSheets.button_primary(40))
        self.open_btn.clicked.connect(self.open_video)
        
        self.play_btn = QPushButton("Phát")
        self.play_btn.setMinimumHeight(40)
        self.play_btn.setEnabled(False)
        self.play_btn.setStyleSheet(StyleSheets.button_success(40))
        self.play_btn.clicked.connect(self.toggle_play)
        
        self.stop_btn = QPushButton("Dừng")
        self.stop_btn.setMinimumHeight(40)
        self.stop_btn.setEnabled(False)
        self.stop_btn.setStyleSheet(StyleSheets.button_danger(40))
        self.stop_btn.clicked.connect(self.stop_video)
        
        controls_layout.addWidget(self.open_btn)
        controls_layout.addWidget(self.play_btn)
        controls_layout.addWidget(self.stop_btn)
        
        # Separator
        controls_layout.addStretch()
        
        # Fullscreen button
        self.fullscreen_btn = QPushButton("Toan man hinh")
        self.fullscreen_btn.setMinimumHeight(40)
        self.fullscreen_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Colors.GRAY_700};
                color: white;
                border: none;
                border-radius: 6px;
                padding: 0 15px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {Colors.GRAY_600};
            }}
        """)
        self.fullscreen_btn.clicked.connect(self.toggle_fullscreen)
        controls_layout.addWidget(self.fullscreen_btn)
        
        layout.addLayout(controls_layout)
        
        # Fullscreen state
        self.is_fullscreen = False
        
        self.setLayout(layout)
    
    def open_video(self):
        """Mở hộp thoại chọn video"""
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Chọn Video", "",
            "Video Files (*.mp4 *.avi *.mov *.mkv *.flv *.wmv)"
        )
        
        if filepath:
            self.load_video(filepath)
    
    def load_video(self, filepath):
        """Tải video"""
        try:
            self.video_path = filepath
            self.cap = cv2.VideoCapture(filepath)
            
            if not self.cap.isOpened():
                QMessageBox.critical(self, "Lỗi", "Không thể mở video!")
                return False
            
            self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
            self.fps = int(self.cap.get(cv2.CAP_PROP_FPS)) or 30
            self.current_frame = 0
            
            # Reset tracker và stats
            self.tracker.reset()
            self.raw_detection_count = 0
            
            self.progress_slider.setMaximum(self.total_frames)
            self.progress_slider.setValue(0)
            self.frame_label.setText(f"Frame: 0/{self.total_frames}")
            self.fps_label.setText(f"FPS: {self.fps}")
            self.detection_label.setText("Biển unique: 0")
            
            ret, frame = self.cap.read()
            if ret:
                self._display_frame(frame)
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            
            self.play_btn.setEnabled(True)
            self.stop_btn.setEnabled(True)
            
            logger.info(f"Da tai video: {filepath}, {self.total_frames} frames @ {self.fps} FPS")
            
            # Emit signal da load video moi
            self.video_loaded.emit(filepath)
            
            return True
            
        except Exception as e:
            logger.error(f"Lỗi tải video: {e}")
            QMessageBox.critical(self, "Lỗi", f"Lỗi tải video: {e}")
            return False
    
    def toggle_play(self):
        """Bật/tắt phát"""
        if self.is_playing:
            self.pause()
        else:
            self.play()
    
    def play(self):
        """Bat dau phat"""
        if self.cap is None:
            return
        
        self.is_playing = True
        self.play_btn.setText("Tam Dung")
        self.play_btn.setStyleSheet(StyleSheets.button_warning(40))
        
        # Reset stats khi bat dau phat tu dau
        if self.current_frame == 0:
            self.all_confidences = []
            self.video_start_time = time.time()
        
        interval = int(1000 / self.fps)
        self.timer.start(interval)
        logger.info("Bat dau phat video")
    
    def pause(self):
        """Tạm dừng"""
        self.is_playing = False
        self.play_btn.setText("Tiếp Tục")
        self.play_btn.setStyleSheet(StyleSheets.button_success(40))
        self.timer.stop()
        logger.info("Tạm dừng video")
    
    def stop_video(self):
        """Dừng và reset"""
        self.timer.stop()
        self.is_playing = False
        self.play_btn.setText("Phát")
        self.play_btn.setStyleSheet(StyleSheets.button_success(40))
        
        # Emit summary trước khi reset
        self._emit_summary()
        
        if self.cap:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self.current_frame = 0
            self.progress_slider.setValue(0)
            self.frame_label.setText(f"Frame: 0/{self.total_frames}")
            
            ret, frame = self.cap.read()
            if ret:
                self._display_frame(frame)
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        
        logger.info("Đã dừng video")
    
    def _emit_summary(self):
        """Phát tín hiệu kết quả tổng hợp"""
        summary = {
            'video_path': self.video_path,
            'total_frames': self.total_frames,
            'processed_frames': self.current_frame,
            'raw_detections': self.raw_detection_count,
            'unique_signs_total': self.tracker.get_total_unique(),
            'unique_signs_by_class': self.tracker.get_summary()
        }
        self.video_finished.emit(summary)
    
    def _process_frame(self):
        """Xử lý và hiển thị frame tiếp theo"""
        if self.cap is None:
            return
        
        ret, frame = self.cap.read()
        
        if not ret:
            # Hết video
            self.pause()
            self._emit_summary()
            self._show_completion_dialog()
            return
        
        self.current_frame += 1
        
        if self.detector and self.detector.model:
            h, w = frame.shape[:2]
            
            # Dùng tiling cho video lớn
            if self.use_tiling and (h > self.tiling_threshold or w > self.tiling_threshold):
                # Tiling mode: chia nhỏ frame để detect biển nhỏ/xa
                detections, annotated = detect_with_tiling(
                    frame, self.detector, 
                    tile_size=640, 
                    overlap=0.2, 
                    conf_threshold=0.35  # Threshold thấp hơn cho tiling
                )
            else:
                # Normal mode: detect trực tiếp
                detections, annotated, _ = self.detector.detect(
                    frame, conf_threshold=self.confidence, iou_threshold=0.45
                )
            
            # Cập nhật tracker
            self.raw_detection_count += len(detections)
            self.tracker.update(detections, self.current_frame)
            
            self._display_frame(annotated)
            
            # Hien thi so bien unique
            unique_total = self.tracker.get_total_unique()
            self.detection_label.setText(
                f"Bien unique: {unique_total} (raw: {self.raw_detection_count})"
            )
            
            # Thu thap confidence tu moi detection
            for det in detections:
                conf = det.get('confidence', 0)
                if conf > 0:
                    self.all_confidences.append(conf)
            
            # Tinh thong ke confidence
            conf_avg = sum(self.all_confidences) / len(self.all_confidences) if self.all_confidences else 0
            conf_min = min(self.all_confidences) if self.all_confidences else 0
            conf_max = max(self.all_confidences) if self.all_confidences else 0
            
            # Tinh detection rate (detections/giay)
            elapsed = time.time() - self.video_start_time if self.video_start_time else 1
            detection_rate = self.raw_detection_count / elapsed if elapsed > 0 else 0
            
            # Emit realtime update de UI cap nhat ngay
            realtime_data = {
                'frame': self.current_frame,
                'total_frames': self.total_frames,
                'raw_detections': self.raw_detection_count,
                'unique_total': unique_total,
                'unique_by_class': self.tracker.get_summary(),
                'current_detections': detections,
                # Thong ke chi tiet
                'conf_avg': conf_avg,
                'conf_min': conf_min,
                'conf_max': conf_max,
                'detection_rate': detection_rate,
                'fps': self.fps,
                'elapsed_time': elapsed
            }
            self.realtime_update.emit(realtime_data)
            
            self.frame_processed.emit(self.current_frame, self.total_frames, detections)
        else:
            self._display_frame(frame)
        
        self.progress_slider.setValue(self.current_frame)
        self.frame_label.setText(f"Frame: {self.current_frame}/{self.total_frames}")
    
    def _show_completion_dialog(self):
        """Hiển thị dialog kết quả khi video hết"""
        summary = self.tracker.get_summary()
        unique_total = self.tracker.get_total_unique()
        
        if not summary:
            msg = "Không phát hiện biển báo nào trong video."
        else:
            # Sắp xếp theo số lượng giảm dần
            sorted_signs = sorted(summary.items(), key=lambda x: x[1], reverse=True)
            
            msg = f"TỔNG KẾT VIDEO\n\n"
            msg += f"Tổng frames: {self.total_frames}\n"
            msg += f"Detections raw: {self.raw_detection_count}\n"
            msg += f"Biển unique (sau lọc trùng): {unique_total}\n\n"
            msg += "CHI TIẾT CÁC LOẠI BIỂN:\n"
            msg += "-" * 40 + "\n"
            
            for class_name, count in sorted_signs:
                msg += f"  {class_name}: {count}\n"
        
        QMessageBox.information(self, "Ket Qua Video", msg)
        
        # Emit signal để cập nhật panel kết quả
        self._emit_summary()
    
    def _display_frame(self, frame):
        """Hien thi frame len label voi zoom va pan"""
        try:
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = frame_rgb.shape
            bytes_per_line = ch * w
            
            qt_image = QImage(frame_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(qt_image)
            
            # Luu pixmap cho pan
            self.current_frame_pixmap = pixmap
            
            # Ap dung zoom scale va pan offset
            zoom_scale = getattr(self, 'zoom_scale', 1.0)
            label_size = self.video_label.size()
            
            # Tinh kich thuoc scaled voi zoom
            target_w = int(label_size.width() * zoom_scale)
            target_h = int(label_size.height() * zoom_scale)
            
            scaled = pixmap.scaled(
                target_w, target_h,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            
            # Ap dung pan offset
            from PyQt5.QtGui import QPainter
            
            result = QPixmap(label_size)
            result.fill(Qt.black)
            
            painter = QPainter(result)
            
            # Tinh vi tri ve voi pan offset
            pan_x = getattr(self, 'pan_offset_x', 0)
            pan_y = getattr(self, 'pan_offset_y', 0)
            x = (label_size.width() - scaled.width()) // 2 + pan_x
            y = (label_size.height() - scaled.height()) // 2 + pan_y
            
            painter.drawPixmap(x, y, scaled)
            painter.end()
            
            self.video_label.setPixmap(result)
            
        except Exception as e:
            logger.error(f"Loi hien thi frame: {e}")
    
    def _on_slider_pressed(self):
        """Tạm dừng khi kéo slider"""
        if self.is_playing:
            self.timer.stop()
    
    def _on_slider_released(self):
        """Tua đến vị trí khi thả slider"""
        if self.cap:
            frame_pos = self.progress_slider.value()
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_pos)
            self.current_frame = frame_pos
            
            ret, frame = self.cap.read()
            if ret:
                if self.detector and self.detector.model:
                    _, annotated, _ = self.detector.detect(frame)
                    self._display_frame(annotated)
                else:
                    self._display_frame(frame)
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_pos)
            
            if self.is_playing:
                interval = int(1000 / self.fps)
                self.timer.start(interval)
    
    def set_confidence(self, conf):
        """Dat nguong confidence"""
        self.confidence = conf
    
    # === ZOOM METHODS ===
    def zoom_in(self):
        """Tang zoom 10%"""
        current = self.zoom_slider.value()
        self.zoom_slider.setValue(min(200, current + 10))
    
    def zoom_out(self):
        """Giam zoom 10%"""
        current = self.zoom_slider.value()
        self.zoom_slider.setValue(max(50, current - 10))
    
    def on_zoom_changed(self, value):
        """Khi zoom slider thay doi"""
        self.zoom_scale = value / 100.0
        self.zoom_value_label.setText(f"{value}%")
        
        # Refresh display neu dang pause
        if self.cap and not self.is_playing:
            current_pos = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES))
            if current_pos > 0:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, current_pos - 1)
                ret, frame = self.cap.read()
                if ret:
                    if self.detector and self.detector.model:
                        _, annotated, _ = self.detector.detect(frame)
                        self._display_frame(annotated)
                    else:
                        self._display_frame(frame)
    
    def toggle_fullscreen(self):
        """Bat/tat fullscreen mode"""
        main_window = self.window()
        
        if self.is_fullscreen:
            # Thoat fullscreen
            main_window.showNormal()
            self.fullscreen_btn.setText("Toan man hinh")
            self.is_fullscreen = False
        else:
            # Vao fullscreen
            main_window.showFullScreen()
            self.fullscreen_btn.setText("Thoat (ESC)")
            self.is_fullscreen = True
    
    def keyPressEvent(self, event):
        """Xu ly phim tat"""
        if event.key() == Qt.Key_Escape and self.is_fullscreen:
            self.toggle_fullscreen()
        elif event.key() == Qt.Key_Space:
            self.toggle_play()
        else:
            super().keyPressEvent(event)
    
    def cleanup(self):
        """Don dep tai nguyen"""
        self.timer.stop()
        if self.cap:
            self.cap.release()
            self.cap = None
    
    # === MOUSE EVENTS FOR PAN/ZOOM ===
    
    def _on_video_mouse_press(self, event):
        """Bat dau pan khi giu chuot"""
        if event.button() == Qt.LeftButton:
            self.is_panning = True
            self.last_mouse_pos = event.pos()
            self.video_label.setCursor(Qt.ClosedHandCursor)
    
    def _on_video_mouse_move(self, event):
        """Di chuyen video khi dang pan"""
        if self.is_panning and self.last_mouse_pos:
            delta = event.pos() - self.last_mouse_pos
            self.pan_offset_x += delta.x()
            self.pan_offset_y += delta.y()
            self.last_mouse_pos = event.pos()
            
            # Refresh display voi pan moi
            self._refresh_display_with_pan()
    
    def _on_video_mouse_release(self, event):
        """Ket thuc pan"""
        if event.button() == Qt.LeftButton:
            self.is_panning = False
            self.last_mouse_pos = None
            self.video_label.setCursor(Qt.OpenHandCursor)
    
    def _on_video_wheel(self, event):
        """Zoom bang scroll wheel"""
        delta = event.angleDelta().y()
        
        if delta > 0:
            # Zoom in
            new_value = min(200, self.zoom_slider.value() + 10)
        else:
            # Zoom out
            new_value = max(50, self.zoom_slider.value() - 10)
        
        self.zoom_slider.setValue(new_value)
    
    def _on_video_double_click(self, event):
        """Reset zoom va pan khi double click"""
        self.zoom_slider.setValue(100)
        self.pan_offset_x = 0
        self.pan_offset_y = 0
        self._refresh_display_with_pan()
    
    def _refresh_display_with_pan(self):
        """Refresh hien thi voi offset pan hien tai"""
        if self.current_frame_pixmap is None:
            return
        
        zoom_scale = getattr(self, 'zoom_scale', 1.0)
        label_size = self.video_label.size()
        
        # Tinh kich thuoc scaled
        target_w = int(label_size.width() * zoom_scale)
        target_h = int(label_size.height() * zoom_scale)
        
        scaled = self.current_frame_pixmap.scaled(
            target_w, target_h,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        
        # Tao pixmap voi pan offset
        from PyQt5.QtGui import QPainter
        
        result = QPixmap(label_size)
        result.fill(Qt.black)
        
        painter = QPainter(result)
        
        # Tinh vi tri ve voi pan offset
        x = (label_size.width() - scaled.width()) // 2 + self.pan_offset_x
        y = (label_size.height() - scaled.height()) // 2 + self.pan_offset_y
        
        painter.drawPixmap(x, y, scaled)
        painter.end()
        
        self.video_label.setPixmap(result)
