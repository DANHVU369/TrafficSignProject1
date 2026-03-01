"""
YOLO Detector Module - Hybrid Detection + Classification
- Video thuc te: Two-stage (detection -> classification)
- Anh crop nho: Direct classification (GTSRB)
"""

from ultralytics import YOLO
import cv2
import numpy as np
import os
import logging
from pathlib import Path
import time

# Import centralized config
from core.config import (
    DEFAULT_CONFIDENCE,
    DEFAULT_IOU_THRESHOLD,
    INFERENCE_IMAGE_SIZE,
    CORE_DIR,
    PROJECT_ROOT
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HybridDetector:
    """
    Hybrid detector: 
    - Anh lon (video): Detection -> Classification
    - Anh nho (crop): Direct Classification
    """
    
    # Nguong de xac dinh anh nho vs lon
    SMALL_IMAGE_THRESHOLD = 300  # Anh < 300px -> direct classification
    
    def __init__(self):
        # Model paths
        self.detection_model_path = CORE_DIR / "bestDetectTrafficSign.pt"
        self.classification_model_path = PROJECT_ROOT / "runs" / "detect" / "train" / "weights" / "best.pt"
        
        self.detection_model = None
        self.classification_model = None
        self.class_names = None
        self.model = None  # Compatibility
        
    def load_model(self):
        """Load ca 2 models"""
        try:
            # Load classification model (GTSRB 43 classes) - REQUIRED
            if not self.classification_model_path.exists():
                logger.error(f"Classification model not found: {self.classification_model_path}")
                return False
            
            logger.info(f"Loading classification model: {self.classification_model_path}")
            self.classification_model = YOLO(str(self.classification_model_path))
            self.class_names = self.classification_model.names
            
            # Load detection model (4 classes) - OPTIONAL
            if self.detection_model_path.exists():
                logger.info(f"Loading detection model: {self.detection_model_path}")
                self.detection_model = YOLO(str(self.detection_model_path))
            else:
                logger.warning(f"Detection model not found, using classification only")
                self.detection_model = None
            
            # Warmup
            dummy = np.zeros((640, 640, 3), dtype=np.uint8)
            self.classification_model.predict(dummy, verbose=False)
            if self.detection_model:
                self.detection_model.predict(dummy, verbose=False)
            
            # Set model for compatibility
            self.model = self.classification_model
            
            logger.info(f"Hybrid detector loaded: {len(self.class_names)} classes")
            return True
            
        except Exception as e:
            logger.error(f"Error loading models: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def detect(self, frame, conf_threshold=0.4, iou_threshold=0.45):
        """
        Hybrid detection:
        - Anh nho: Direct classification (GTSRB)
        - Anh lon: Two-stage detection
        """
        if self.classification_model is None:
            return [], frame, 0.0
        
        try:
            start_time = time.time()
            h, w = frame.shape[:2]
            
            # Xac dinh loai anh
            is_small_image = max(h, w) < self.SMALL_IMAGE_THRESHOLD
            
            if is_small_image or self.detection_model is None:
                # === DIRECT CLASSIFICATION (cho anh crop nho) ===
                detections = self._classify_direct(frame, conf_threshold)
            else:
                # === TWO-STAGE DETECTION (cho video/anh lon) ===
                detections = self._detect_two_stage(frame, conf_threshold, iou_threshold)
                
                # Fallback: Neu khong detect duoc gi, thu classification truc tiep
                if not detections and max(h, w) < 800:
                    detections = self._classify_direct(frame, conf_threshold * 0.8)
            
            inference_time = (time.time() - start_time) * 1000  # ms
            
            # Annotate frame
            annotated = self._draw_detections(frame, detections)
            
            return detections, annotated, inference_time
            
        except Exception as e:
            logger.error(f"Detection error: {e}")
            import traceback
            traceback.print_exc()
            return [], frame, 0.0
    
    def detect_simple(self, frame, conf_threshold=0.4, iou_threshold=0.45):
        """
        Simple detection - chi dung classification model truc tiep
        Su dung cho Snapshot/Camera tab de co ket qua tot hon
        """
        if self.classification_model is None:
            return [], frame, 0.0
        
        try:
            start_time = time.time()
            
            # Luon dung classification truc tiep
            detections = self._classify_direct(frame, conf_threshold)
            
            inference_time = (time.time() - start_time) * 1000
            annotated = self._draw_detections(frame, detections)
            
            return detections, annotated, inference_time
            
        except Exception as e:
            logger.error(f"Simple detection error: {e}")
            return [], frame, 0.0
    
    def _classify_direct(self, frame, conf_threshold):
        """Classification truc tiep tren anh (khong can detection truoc)"""
        detections = []
        
        # Resize neu qua nho
        h, w = frame.shape[:2]
        if max(h, w) < 64:
            frame = cv2.resize(frame, (128, 128))
        
        results = self.classification_model.predict(
            frame,
            conf=conf_threshold,
            verbose=False
        )
        
        result = results[0]
        
        for box in result.boxes:
            class_id = int(box.cls[0])
            confidence = float(box.conf[0])
            x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].cpu().numpy()]
            
            detections.append({
                'class_id': class_id,
                'class': self.class_names[class_id],
                'confidence': confidence,
                'bbox': [x1, y1, x2, y2],
                'detection_class': 'direct'
            })
        
        return detections
    
    def _detect_two_stage(self, frame, conf_threshold, iou_threshold):
        """Two-stage: Detection -> Classification"""
        detections = []
        
        # Stage 1: Detection
        det_results = self.detection_model.predict(
            frame,
            conf=conf_threshold,
            iou=iou_threshold,
            imgsz=640,
            verbose=False
        )
        
        det_result = det_results[0]
        h, w = frame.shape[:2]
        
        for box in det_result.boxes:
            x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].cpu().numpy()]
            det_conf = float(box.conf[0])
            det_class = self.detection_model.names[int(box.cls[0])]
            
            # === LOC ASPECT RATIO DE LOAI XE ===
            box_w = x2 - x1
            box_h = y2 - y1
            
            # Bo qua object qua nho (< 15px) - tang de giam false positive
            if box_w < 15 or box_h < 15:
                continue
            
            # Bo qua object qua lon (> 300px) - thuong la loi nhan dien
            if box_w > 300 or box_h > 300:
                continue
            
            # === FILTER VI TRI: Bo qua vung phu de (20% cuoi frame) ===
            # Phu de video thuong nam o phia duoi, bien bao that khong o day
            if y1 > h * 0.80:
                continue
            
            # Tinh aspect ratio
            aspect_ratio = max(box_w, box_h) / max(min(box_w, box_h), 1)
            
            # Bien bao thuong vuong/tron (aspect ~1.0-2.0)
            # Giam nguong de loai cac object dai (xe, bang quang cao...)
            if aspect_ratio > 2.5:
                continue  # Bo qua xe va object dai
            
            # Stage 2: Classification tren crop
            pad = 10
            crop_x1 = max(0, x1 - pad)
            crop_y1 = max(0, y1 - pad)
            crop_x2 = min(w, x2 + pad)
            crop_y2 = min(h, y2 + pad)
            
            sign_crop = frame[crop_y1:crop_y2, crop_x1:crop_x2]
            
            if sign_crop.size > 0:
                # Resize for better classification
                sign_crop = cv2.resize(sign_crop, (128, 128))
                
                cls_results = self.classification_model.predict(
                    sign_crop,
                    conf=0.25,  # Lower threshold
                    verbose=False
                )
                
                cls_result = cls_results[0]
                
                if len(cls_result.boxes) > 0:
                    best_box = cls_result.boxes[0]
                    final_class = self.classification_model.names[int(best_box.cls[0])]
                    final_conf = float(best_box.conf[0])
                    final_class_id = int(best_box.cls[0])
                else:
                    # Fallback to detection class
                    final_class = det_class
                    final_conf = det_conf
                    final_class_id = int(box.cls[0])
            else:
                final_class = det_class
                final_conf = det_conf
                final_class_id = int(box.cls[0])
            
            detections.append({
                'class_id': final_class_id,
                'class': final_class,
                'confidence': final_conf,
                'bbox': [x1, y1, x2, y2],
                'detection_class': det_class
            })
        
        return detections
    
    def _draw_detections(self, frame, detections):
        """Draw detection boxes on frame - LARGE FONT"""
        annotated = frame.copy()
        h, w = frame.shape[:2]
        
        # Font scale to hon de de doc - min 1.0, max 1.5
        base_scale = max(w, h) / 800  # Tang tu 1000 xuong 800
        font_scale = max(1.0, min(1.5, base_scale))  # Min 1.0 thay vi 0.6
        font_thickness = max(2, int(font_scale * 2.5))  # Day hon
        box_thickness = max(3, int(font_scale * 3))  # Day hon
        
        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            class_name = det['class']
            conf = det['confidence']
            
            # Color based on detection class
            det_class = det.get('detection_class', '')
            if 'prohibitory' in str(det_class).lower():
                color = (0, 0, 255)  # Red
            elif 'danger' in str(det_class).lower():
                color = (0, 165, 255)  # Orange
            elif 'mandatory' in str(det_class).lower():
                color = (255, 0, 0)  # Blue
            else:
                color = (0, 255, 0)  # Green
            
            # Draw box
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, box_thickness)
            
            # Draw label - LARGE FONT
            label = f"{class_name} {conf:.2f}"
            label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, font_thickness)
            
            # Label position
            label_y = y1 - 10 if y1 > 40 else y2 + label_size[1] + 10
            
            # Background
            cv2.rectangle(annotated, 
                         (x1, label_y - label_size[1] - 8), 
                         (x1 + label_size[0] + 8, label_y + 8), 
                         color, -1)
            
            # Text
            cv2.putText(annotated, label, (x1 + 4, label_y),
                       cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), font_thickness)
        
        return annotated
    
    def draw_detections(self, frame, detections, show_boxes=True, 
                       show_labels=True, show_conf=True):
        """Compatibility method"""
        return self._draw_detections(frame, detections)


# Aliases for backward compatibility
YOLODetector = HybridDetector
TwoStageDetector = HybridDetector
TrafficSignDetector = HybridDetector