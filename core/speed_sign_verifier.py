"""
Speed Sign Verifier
Xác minh lại biển báo tốc độ bằng OCR để giảm false positives
"""

import cv2
import numpy as np
import re
from typing import Optional, Tuple

class SpeedSignVerifier:
    """Verify speed limit signs using OCR"""
    
    def __init__(self):
        self.speed_classes = [
            'Speed limit (20km/h)',
            'Speed limit (30km/h)', 
            'Speed limit (50km/h)',
            'Speed limit (60km/h)',
            'Speed limit (70km/h)',
            'Speed limit (80km/h)',
            'Speed limit (100km/h)',
            'Speed limit (120km/h)',
        ]
        
        # Map class names to speed values
        self.class_to_speed = {
            'Speed limit (20km/h)': 20,
            'Speed limit (30km/h)': 30,
            'Speed limit (50km/h)': 50,
            'Speed limit (60km/h)': 60,
            'Speed limit (70km/h)': 70,
            'Speed limit (80km/h)': 80,
            'Speed limit (100km/h)': 100,
            'Speed limit (120km/h)': 120,
        }
    
    def is_speed_sign(self, class_name: str) -> bool:
        """Check if detection is a speed limit sign"""
        return class_name in self.speed_classes
    
    def extract_speed_from_roi(self, image: np.ndarray, bbox: list) -> Optional[int]:
        """
        Extract speed value from ROI using simple image processing
        
        Args:
            image: Full image
            bbox: [x1, y1, x2, y2]
            
        Returns:
            Detected speed value or None
        """
        try:
            x1, y1, x2, y2 = bbox
            
            # Crop ROI
            roi = image[y1:y2, x1:x2]
            
            if roi.size == 0:
                return None
            
            # Resize to standard size for better processing
            roi = cv2.resize(roi, (100, 100))
            
            # Convert to grayscale
            gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
            
            # Apply threshold to get black text on white background
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Try to use pytesseract if available
            try:
                import pytesseract
                
                # Configure tesseract for digits only
                custom_config = r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789'
                text = pytesseract.image_to_string(binary, config=custom_config)
                
                # Extract numbers
                numbers = re.findall(r'\d+', text)
                
                if numbers:
                    speed = int(numbers[0])
                    
                    # Validate speed (must be one of valid speeds)
                    valid_speeds = [20, 30, 50, 60, 70, 80, 100, 120]
                    if speed in valid_speeds:
                        return speed
                    
                    # Try to find closest valid speed
                    closest = min(valid_speeds, key=lambda x: abs(x - speed))
                    if abs(closest - speed) <= 10:  # Allow 10 km/h tolerance
                        return closest
                
            except ImportError:
                # Tesseract not available, use template matching
                return self._template_matching(roi)
            
            return None
            
        except Exception as e:
            return None
    
    def _template_matching(self, roi: np.ndarray) -> Optional[int]:
        """
        Simple template matching for speed values
        (Fallback when OCR not available)
        """
        # This is a simplified version
        # In production, you would have templates for each digit
        return None
    
    def verify_detection(self, image: np.ndarray, detection: dict) -> dict:
        """
        Verify a speed sign detection
        
        Args:
            image: Full image
            detection: Detection dict with 'class', 'confidence', 'bbox'
            
        Returns:
            Updated detection with verification info
        """
        class_name = detection['class']
        
        # Only verify speed signs
        if not self.is_speed_sign(class_name):
            detection['verified'] = True
            detection['verification_method'] = 'not_speed_sign'
            return detection
        
        # Extract predicted speed from class name
        predicted_speed = self.class_to_speed.get(class_name)
        
        # Try to verify using OCR
        detected_speed = self.extract_speed_from_roi(image, detection['bbox'])
        
        if detected_speed is not None:
            # Compare predicted vs detected
            if detected_speed == predicted_speed:
                detection['verified'] = True
                detection['verification_method'] = 'ocr_match'
                detection['ocr_speed'] = detected_speed
            else:
                # OCR disagrees with model prediction
                detection['verified'] = False
                detection['verification_method'] = 'ocr_mismatch'
                detection['ocr_speed'] = detected_speed
                detection['corrected_class'] = f'Speed limit ({detected_speed}km/h)'
                detection['original_class'] = class_name
                
                # Lower confidence since there's disagreement
                detection['confidence'] *= 0.7
        else:
            # OCR failed, trust model but mark as unverified
            detection['verified'] = False
            detection['verification_method'] = 'ocr_failed'
        
        return detection
    
    def verify_batch(self, image: np.ndarray, detections: list) -> list:
        """
        Verify all detections in a batch
        
        Args:
            image: Full image
            detections: List of detection dicts
            
        Returns:
            List of verified detections
        """
        verified = []
        
        for det in detections:
            verified_det = self.verify_detection(image, det.copy())
            verified.append(verified_det)
        
        return verified


# Example usage
if __name__ == "__main__":
    verifier = SpeedSignVerifier()
    
    # Test
    test_detection = {
        'class': 'Speed limit (30km/h)',
        'confidence': 0.58,
        'bbox': [100, 100, 200, 200]
    }
    
    print("Testing Speed Sign Verifier...")
    print(f"Input: {test_detection}")
    
    # Note: Would need actual image to test fully
    print("\n✅ Verifier initialized successfully")
    print("📝 To use: Install pytesseract for OCR verification")
    print("   pip install pytesseract")
