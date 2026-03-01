"""
Label Exporter - Export detections to YOLO format
For training continuation and data collection
"""

import os
from pathlib import Path
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def convert_to_yolo_format(bbox, image_width, image_height):
    """
    Convert bounding box from [x1, y1, x2, y2] to YOLO format
    
    Args:
        bbox: [x1, y1, x2, y2] pixel coordinates
        image_width: Image width in pixels
        image_height: Image height in pixels
        
    Returns:
        tuple: (x_center, y_center, width, height) normalized 0-1
    """
    x1, y1, x2, y2 = bbox
    
    # Calculate center and dimensions
    x_center = (x1 + x2) / 2.0
    y_center = (y1 + y2) / 2.0
    width = x2 - x1
    height = y2 - y1
    
    # Normalize to 0-1
    x_center /= image_width
    y_center /= image_height
    width /= image_width
    height /= image_height
    
    # Clamp values to valid range
    x_center = max(0.0, min(1.0, x_center))
    y_center = max(0.0, min(1.0, y_center))
    width = max(0.0, min(1.0, width))
    height = max(0.0, min(1.0, height))
    
    return x_center, y_center, width, height


def export_single_image_labels(detections, image_width, image_height, output_path):
    """
    Export detections for a single image to YOLO label file
    
    Args:
        detections: List of detection dicts with 'class_id' and 'bbox'
        image_width: Image width in pixels
        image_height: Image height in pixels
        output_path: Path to save .txt file
        
    Returns:
        bool: Success status
    """
    try:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        lines = []
        for det in detections:
            class_id = det.get('class_id', 0)
            bbox = det.get('bbox', [0, 0, 0, 0])
            
            # Convert to YOLO format
            x_center, y_center, width, height = convert_to_yolo_format(
                bbox, image_width, image_height
            )
            
            # Format: <class_id> <x_center> <y_center> <width> <height>
            line = f"{class_id} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}"
            lines.append(line)
        
        # Write to file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        
        logger.info(f"Exported {len(lines)} labels to {output_path}")
        return True
        
    except Exception as e:
        logger.error(f"Error exporting labels: {e}")
        return False


def export_batch_labels(results_list, output_dir):
    """
    Export labels for multiple images
    
    Args:
        results_list: List of dicts with keys:
            - 'filename': Original image filename
            - 'detections': List of detection dicts
            - 'image_width': Image width
            - 'image_height': Image height
        output_dir: Directory to save label files
        
    Returns:
        dict: Summary with 'total', 'success', 'failed'
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    success_count = 0
    failed_count = 0
    
    for result in results_list:
        filename = result.get('filename', 'unknown.jpg')
        detections = result.get('detections', [])
        img_w = result.get('image_width', 640)
        img_h = result.get('image_height', 480)
        
        # Change extension to .txt
        label_filename = Path(filename).stem + '.txt'
        label_path = output_dir / label_filename
        
        if export_single_image_labels(detections, img_w, img_h, label_path):
            success_count += 1
        else:
            failed_count += 1
    
    summary = {
        'total': len(results_list),
        'success': success_count,
        'failed': failed_count,
        'output_dir': str(output_dir)
    }
    
    logger.info(f"Batch export complete: {success_count}/{len(results_list)} files")
    return summary


def create_classes_file(class_names, output_path):
    """
    Create classes.txt file for YOLO dataset
    
    Args:
        class_names: Dict or list of class names
        output_path: Path to save classes.txt
    """
    output_path = Path(output_path)
    
    try:
        if isinstance(class_names, dict):
            # Sort by ID and get names
            sorted_classes = sorted(class_names.items(), key=lambda x: x[0])
            names = [name for _, name in sorted_classes]
        else:
            names = list(class_names)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(names))
        
        logger.info(f"Created classes.txt with {len(names)} classes")
        return True
        
    except Exception as e:
        logger.error(f"Error creating classes.txt: {e}")
        return False


def create_data_yaml(train_path, val_path, class_names, output_path):
    """
    Create data.yaml for YOLOv8 training
    
    Args:
        train_path: Path to training images
        val_path: Path to validation images
        class_names: Dict or list of class names
        output_path: Path to save data.yaml
    """
    try:
        if isinstance(class_names, dict):
            nc = len(class_names)
            names_list = [class_names[i] for i in range(nc)]
        else:
            nc = len(class_names)
            names_list = list(class_names)
        
        yaml_content = f"""# Traffic Sign Detection Dataset
# Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

path: .
train: {train_path}
val: {val_path}

nc: {nc}

names:
"""
        for i, name in enumerate(names_list):
            yaml_content += f"  {i}: {name}\n"
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(yaml_content)
        
        logger.info(f"Created data.yaml at {output_path}")
        return True
        
    except Exception as e:
        logger.error(f"Error creating data.yaml: {e}")
        return False
