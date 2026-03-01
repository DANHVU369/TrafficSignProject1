"""
Report Exporter - Export detection results to CSV and PDF
"""

import csv
from pathlib import Path
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def export_csv(results_list, output_path, include_detections=True):
    """
    Export batch processing results to CSV
    
    Args:
        results_list: List of dicts with detection results
        output_path: Path to save CSV file
        include_detections: Include individual detection details
        
    Returns:
        bool: Success status
    """
    try:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            if include_detections:
                # Detailed format with each detection as a row
                fieldnames = [
                    'image_file', 'detection_id', 'class_name', 'class_id',
                    'confidence', 'x1', 'y1', 'x2', 'y2', 'inference_time_ms'
                ]
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                
                for result in results_list:
                    filename = result.get('filename', 'unknown')
                    inference_time = result.get('inference_time', 0)
                    detections = result.get('detections', [])
                    
                    if detections:
                        for i, det in enumerate(detections):
                            bbox = det.get('bbox', [0, 0, 0, 0])
                            writer.writerow({
                                'image_file': filename,
                                'detection_id': i + 1,
                                'class_name': det.get('class', ''),
                                'class_id': det.get('class_id', 0),
                                'confidence': f"{det.get('confidence', 0):.4f}",
                                'x1': int(bbox[0]),
                                'y1': int(bbox[1]),
                                'x2': int(bbox[2]),
                                'y2': int(bbox[3]),
                                'inference_time_ms': f"{inference_time:.1f}"
                            })
                    else:
                        # No detections for this image
                        writer.writerow({
                            'image_file': filename,
                            'detection_id': 0,
                            'class_name': 'NO_DETECTION',
                            'class_id': -1,
                            'confidence': 0,
                            'x1': 0, 'y1': 0, 'x2': 0, 'y2': 0,
                            'inference_time_ms': f"{inference_time:.1f}"
                        })
            else:
                # Summary format with one row per image
                fieldnames = [
                    'image_file', 'num_detections', 'classes_detected',
                    'avg_confidence', 'inference_time_ms'
                ]
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                
                for result in results_list:
                    detections = result.get('detections', [])
                    classes = list(set(d.get('class', '') for d in detections))
                    avg_conf = sum(d.get('confidence', 0) for d in detections) / len(detections) if detections else 0
                    
                    writer.writerow({
                        'image_file': result.get('filename', 'unknown'),
                        'num_detections': len(detections),
                        'classes_detected': '; '.join(classes),
                        'avg_confidence': f"{avg_conf:.4f}",
                        'inference_time_ms': f"{result.get('inference_time', 0):.1f}"
                    })
        
        logger.info(f"Exported CSV to {output_path}")
        return True
        
    except Exception as e:
        logger.error(f"Error exporting CSV: {e}")
        return False


def export_summary_csv(summary_stats, output_path):
    """
    Export summary statistics to CSV
    
    Args:
        summary_stats: Dict with summary statistics
        output_path: Path to save CSV file
    """
    try:
        output_path = Path(output_path)
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Metric', 'Value'])
            
            for key, value in summary_stats.items():
                writer.writerow([key, value])
        
        logger.info(f"Exported summary to {output_path}")
        return True
        
    except Exception as e:
        logger.error(f"Error exporting summary: {e}")
        return False


def export_accuracy_report(tp, fp, fn, output_path, additional_info=None):
    """
    Export accuracy metrics to CSV
    
    Args:
        tp: True Positives count
        fp: False Positives count
        fn: False Negatives count
        output_path: Path to save CSV file
        additional_info: Optional dict with extra info
    """
    try:
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        accuracy = tp / (tp + fp + fn) if (tp + fp + fn) > 0 else 0
        
        output_path = Path(output_path)
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Accuracy Report'])
            writer.writerow(['Generated', datetime.now().strftime('%Y-%m-%d %H:%M:%S')])
            writer.writerow([])
            
            writer.writerow(['Metric', 'Value'])
            writer.writerow(['True Positives (TP)', tp])
            writer.writerow(['False Positives (FP)', fp])
            writer.writerow(['False Negatives (FN)', fn])
            writer.writerow([])
            writer.writerow(['Precision', f"{precision:.4f}"])
            writer.writerow(['Recall', f"{recall:.4f}"])
            writer.writerow(['F1-Score', f"{f1:.4f}"])
            writer.writerow(['Accuracy', f"{accuracy:.4f}"])
            
            if additional_info:
                writer.writerow([])
                writer.writerow(['Additional Info'])
                for key, value in additional_info.items():
                    writer.writerow([key, value])
        
        logger.info(f"Exported accuracy report to {output_path}")
        return True
        
    except Exception as e:
        logger.error(f"Error exporting accuracy report: {e}")
        return False


def generate_batch_summary(results_list):
    """
    Generate summary statistics from batch results
    
    Args:
        results_list: List of result dicts
        
    Returns:
        dict: Summary statistics
    """
    total_images = len(results_list)
    total_detections = sum(len(r.get('detections', [])) for r in results_list)
    images_with_detections = sum(1 for r in results_list if r.get('detections', []))
    
    all_classes = []
    all_confidences = []
    all_times = []
    
    for result in results_list:
        for det in result.get('detections', []):
            all_classes.append(det.get('class', ''))
            all_confidences.append(det.get('confidence', 0))
        all_times.append(result.get('inference_time', 0))
    
    unique_classes = list(set(all_classes))
    avg_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0
    avg_time = sum(all_times) / len(all_times) if all_times else 0
    total_time = sum(all_times)
    
    # Class distribution
    class_counts = {}
    for cls in all_classes:
        class_counts[cls] = class_counts.get(cls, 0) + 1
    
    return {
        'total_images': total_images,
        'images_with_detections': images_with_detections,
        'images_without_detections': total_images - images_with_detections,
        'total_detections': total_detections,
        'avg_detections_per_image': total_detections / total_images if total_images > 0 else 0,
        'unique_classes': len(unique_classes),
        'unique_class_names': '; '.join(sorted(unique_classes)),
        'avg_confidence': avg_confidence,
        'avg_inference_time_ms': avg_time,
        'total_inference_time_ms': total_time,
        'class_distribution': class_counts
    }
