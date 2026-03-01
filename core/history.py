"""
History Manager Module - ENHANCED VERSION
Manages detection history with thumbnails, filters, and advanced features
"""

import json
import os
import uuid
import csv
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict
import cv2
import numpy as np
import logging

# Import centralized config
from core.config import (
    CAPTURES_DIR,
    HISTORY_FILE,
    THUMBNAILS_DIR,
    HISTORY_PAGE_SIZE,
    HISTORY_THUMBNAIL_SIZE
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HistoryManager:
    """
    Enhanced History Manager
    
    Features:
    - Save with thumbnails
    - Filter by source/date
    - Advanced statistics
    - Export to CSV
    - Cleanup utilities
    """
    
    def __init__(self, history_file=None, captures_dir=None):
        """
        Initialize history manager
        
        Args:
            history_file: Path to history JSON file (uses config default if None)
            captures_dir: Directory for captures and thumbnails (uses config default if None)
        """
        self.history_file = str(history_file) if history_file else str(HISTORY_FILE)
        self.captures_dir = Path(captures_dir) if captures_dir else CAPTURES_DIR
        self.thumbnails_dir = self.captures_dir / 'thumbnails'
        
        # Create directories
        self.captures_dir.mkdir(exist_ok=True)
        self.thumbnails_dir.mkdir(exist_ok=True)
        
        self.history = []
        
        # Load existing history
        self.load()
    
    # ========================================================================
    # CORE METHODS - Add/Get/Delete
    # ========================================================================
    
    def add_entry(self, detections, image, source='camera', image_path=None):
        """
        Add history entry with thumbnail
        
        Args:
            detections: List of detection dicts
            image: numpy array (BGR) of the result image
            source: 'camera' | 'upload' | 'snapshot'
            image_path: Optional path if image already saved
            
        Returns:
            str: Entry ID
        """
        try:
            # Generate unique ID
            entry_id = str(uuid.uuid4())
            timestamp = datetime.now()
            
            # Save main image if not provided
            if image_path is None:
                filename = f"{source}_{timestamp.strftime('%Y%m%d_%H%M%S')}.jpg"
                image_path = str(self.captures_dir / filename)
                cv2.imwrite(image_path, image)
            
            # Generate and save thumbnail
            thumbnail_path = self._create_thumbnail(image, entry_id, timestamp)
            
            # Calculate statistics
            avg_confidence = sum(d['confidence'] for d in detections) / len(detections) if detections else 0.0
            
            # Create entry
            entry = {
                'id': entry_id,
                'timestamp': timestamp.isoformat(),
                'source': source,
                'image_path': image_path,
                'thumbnail_path': thumbnail_path,
                'num_detections': len(detections),
                'avg_confidence': avg_confidence,
                'detections': [
                    {
                        'class': det.get('class', 'Unknown'),
                        'confidence': det.get('confidence', 0.0),
                        'bbox': det.get('bbox', [0, 0, 0, 0])
                    }
                    for det in detections
                ]
            }
            
            self.history.append(entry)
            self.save()
            
            logger.info(f"Added history entry: {entry_id} ({source}, {len(detections)} detections)")
            return entry_id
            
        except Exception as e:
            logger.error(f"Error adding entry: {e}")
            return None
    
    def get_all(self):
        """
        Get all history entries
        
        Returns:
            list: All entries
        """
        return self.history
    
    def get_by_id(self, entry_id):
        """
        Get entry by ID
        
        Args:
            entry_id: Entry UUID
            
        Returns:
            dict: Entry or None
        """
        for entry in self.history:
            if entry.get('id') == entry_id:
                return entry
        return None
    
    def delete_entry(self, entry_id, delete_files=True):
        """
        Delete single entry
        
        Args:
            entry_id: Entry UUID
            delete_files: Whether to delete image files
            
        Returns:
            bool: Success
        """
        try:
            entry = self.get_by_id(entry_id)
            if not entry:
                return False
            
            # Delete files if requested
            if delete_files:
                # Delete main image
                if os.path.exists(entry['image_path']):
                    os.remove(entry['image_path'])
                
                # Delete thumbnail
                if os.path.exists(entry['thumbnail_path']):
                    os.remove(entry['thumbnail_path'])
            
            # Remove from history
            self.history = [e for e in self.history if e['id'] != entry_id]
            self.save()
            
            logger.info(f"Deleted entry: {entry_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting entry: {e}")
            return False
    
    def clear(self, delete_files=True):
        """
        Clear all history
        
        Args:
            delete_files: Whether to delete all image files
        """
        try:
            if delete_files:
                # Delete all images and thumbnails
                for entry in self.history:
                    if os.path.exists(entry['image_path']):
                        os.remove(entry['image_path'])
                    if os.path.exists(entry['thumbnail_path']):
                        os.remove(entry['thumbnail_path'])
            
            self.history = []
            self.save()
            
            logger.info("Cleared all history")
            
        except Exception as e:
            logger.error(f"Error clearing history: {e}")
    
    # ========================================================================
    # FILTER & SORT METHODS
    # ========================================================================
    
    def get_by_source(self, source):
        """
        Filter entries by source
        
        Args:
            source: 'camera' | 'upload' | 'snapshot' | 'all'
            
        Returns:
            list: Filtered entries
        """
        if source == 'all':
            return self.history
        
        return [e for e in self.history if e['source'] == source]
    
    def get_by_date_range(self, start_date=None, end_date=None):
        """
        Filter entries by date range
        
        Args:
            start_date: datetime or None (no start limit)
            end_date: datetime or None (no end limit)
            
        Returns:
            list: Filtered entries
        """
        filtered = []
        
        for entry in self.history:
            entry_date = datetime.fromisoformat(entry['timestamp'])
            
            if start_date and entry_date < start_date:
                continue
            if end_date and entry_date > end_date:
                continue
            
            filtered.append(entry)
        
        return filtered
    
    def get_recent(self, n=20):
        """
        Get recent entries
        
        Args:
            n: Number of entries
            
        Returns:
            list: Recent entries (newest first)
        """
        return sorted(self.history, key=lambda x: x['timestamp'], reverse=True)[:n]
    
    def get_today(self):
        """Get today's entries"""
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        return self.get_by_date_range(start_date=today_start)
    
    def get_this_week(self):
        """Get this week's entries"""
        week_start = datetime.now() - timedelta(days=7)
        return self.get_by_date_range(start_date=week_start)
    
    def get_this_month(self):
        """Get this month's entries"""
        month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return self.get_by_date_range(start_date=month_start)
    
    def get_grouped_by_day(self):
        """
        Group entries by day
        
        Returns:
            dict: {date_str: [entries]}
        """
        grouped = defaultdict(list)
        
        for entry in self.history:
            date = datetime.fromisoformat(entry['timestamp']).date()
            date_str = date.strftime('%Y-%m-%d')
            grouped[date_str].append(entry)
        
        return dict(grouped)
    
    def sort_entries(self, entries, sort_by='newest'):
        """
        Sort entries
        
        Args:
            entries: List of entries to sort
            sort_by: 'newest' | 'oldest' | 'most_detections' | 'highest_confidence'
            
        Returns:
            list: Sorted entries
        """
        if sort_by == 'newest':
            return sorted(entries, key=lambda x: x['timestamp'], reverse=True)
        elif sort_by == 'oldest':
            return sorted(entries, key=lambda x: x['timestamp'])
        elif sort_by == 'most_detections':
            return sorted(entries, key=lambda x: x['num_detections'], reverse=True)
        elif sort_by == 'highest_confidence':
            return sorted(entries, key=lambda x: x['avg_confidence'], reverse=True)
        else:
            return entries
    
    # ========================================================================
    # STATISTICS METHODS
    # ========================================================================
    
    def get_statistics(self):
        """
        Get enhanced statistics
        
        Returns:
            dict: Comprehensive statistics
        """
        if not self.history:
            return {
                'total_captures': 0,
                'total_detections': 0,
                'by_source': {},
                'by_date': {},
                'top_classes': [],
                'avg_confidence_overall': 0.0,
                'most_common_class': None
            }
        
        # Basic counts
        total_captures = len(self.history)
        total_detections = sum(e['num_detections'] for e in self.history)
        
        # By source
        by_source = defaultdict(int)
        for entry in self.history:
            by_source[entry['source']] += 1
        
        # By date
        by_date = {
            'today': len(self.get_today()),
            'this_week': len(self.get_this_week()),
            'this_month': len(self.get_this_month())
        }
        
        # Class statistics
        class_counts = defaultdict(int)
        class_confidences = defaultdict(list)
        
        for entry in self.history:
            for det in entry['detections']:
                class_name = det['class']
                class_counts[class_name] += 1
                class_confidences[class_name].append(det['confidence'])
        
        # Top 5 classes
        top_classes = sorted(class_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        top_classes_with_conf = [
            {
                'class': cls,
                'count': count,
                'avg_confidence': sum(class_confidences[cls]) / len(class_confidences[cls])
            }
            for cls, count in top_classes
        ]
        
        # Most common class
        most_common = max(class_counts.items(), key=lambda x: x[1]) if class_counts else (None, 0)
        
        # Overall average confidence
        all_confidences = [
            det['confidence'] 
            for entry in self.history 
            for det in entry['detections']
        ]
        avg_conf_overall = sum(all_confidences) / len(all_confidences) if all_confidences else 0.0
        
        return {
            'total_captures': total_captures,
            'total_detections': total_detections,
            'by_source': dict(by_source),
            'by_date': by_date,
            'top_classes': top_classes_with_conf,
            'avg_confidence_overall': avg_conf_overall,
            'most_common_class': most_common[0],
            'class_counts': dict(class_counts)
        }
    
    # ========================================================================
    # EXPORT METHODS
    # ========================================================================
    
    def export_to_csv(self, filepath):
        """
        Export history to CSV
        
        Args:
            filepath: Output CSV file path
            
        Returns:
            bool: Success
        """
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                
                # Header
                writer.writerow([
                    'ID',
                    'Timestamp',
                    'Source',
                    'Num Detections',
                    'Avg Confidence',
                    'Classes Detected',
                    'Image Path'
                ])
                
                # Rows
                for entry in self.history:
                    classes = ', '.join([d['class'] for d in entry['detections']])
                    
                    writer.writerow([
                        entry['id'],
                        entry['timestamp'],
                        entry['source'],
                        entry['num_detections'],
                        f"{entry['avg_confidence']:.2%}",
                        classes,
                        entry['image_path']
                    ])
            
            logger.info(f"Exported to CSV: {filepath}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting to CSV: {e}")
            return False
    
    # ========================================================================
    # UTILITY METHODS
    # ========================================================================
    
    def _create_thumbnail(self, image, entry_id, timestamp):
        """
        Create thumbnail from image
        
        Args:
            image: numpy array (BGR)
            entry_id: Entry UUID
            timestamp: datetime
            
        Returns:
            str: Thumbnail path
        """
        try:
            # Resize to 200x200
            h, w = image.shape[:2]
            
            # Calculate aspect ratio preserving resize
            if h > w:
                new_h = 200
                new_w = int(w * (200 / h))
            else:
                new_w = 200
                new_h = int(h * (200 / w))
            
            resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
            
            # Create 200x200 canvas with black background
            thumbnail = np.zeros((200, 200, 3), dtype=np.uint8)
            
            # Center the resized image
            y_offset = (200 - new_h) // 2
            x_offset = (200 - new_w) // 2
            thumbnail[y_offset:y_offset+new_h, x_offset:x_offset+new_w] = resized
            
            # Save thumbnail
            filename = f"thumb_{timestamp.strftime('%Y%m%d_%H%M%S')}_{entry_id[:8]}.jpg"
            thumbnail_path = str(self.thumbnails_dir / filename)
            cv2.imwrite(thumbnail_path, thumbnail)
            
            return thumbnail_path
            
        except Exception as e:
            logger.error(f"Error creating thumbnail: {e}")
            return ""
    
    def cleanup_orphaned_images(self):
        """
        Remove images not in history
        
        Returns:
            tuple: (removed_count, removed_size_mb)
        """
        try:
            # Get all image paths in history
            valid_paths = set()
            for entry in self.history:
                valid_paths.add(entry['image_path'])
                valid_paths.add(entry['thumbnail_path'])
            
            # Find orphaned files
            removed_count = 0
            removed_size = 0
            
            # Check captures directory
            for file in self.captures_dir.glob('*'):
                if file.is_file() and str(file) not in valid_paths:
                    size = file.stat().st_size
                    file.unlink()
                    removed_count += 1
                    removed_size += size
            
            # Check thumbnails directory
            for file in self.thumbnails_dir.glob('*'):
                if file.is_file() and str(file) not in valid_paths:
                    size = file.stat().st_size
                    file.unlink()
                    removed_count += 1
                    removed_size += size
            
            removed_size_mb = removed_size / (1024 * 1024)
            
            logger.info(f"Cleaned up {removed_count} orphaned files ({removed_size_mb:.2f} MB)")
            return removed_count, removed_size_mb
            
        except Exception as e:
            logger.error(f"Error cleaning up: {e}")
            return 0, 0.0
    
    def save(self):
        """Save history to JSON file"""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.history, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Error saving history: {e}")
    
    def load(self):
        """Load history from JSON file"""
        try:
            if os.path.exists(self.history_file):
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    self.history = json.load(f)
                logger.info(f"Loaded {len(self.history)} history entries")
        except Exception as e:
            logger.error(f"Error loading history: {e}")
            self.history = []


# ============================================================================
# USAGE EXAMPLE
# ============================================================================

"""
CÁCH SỬ DỤNG:

# 1. Initialize
manager = HistoryManager()

# 2. Add entry với image
detections = [
    {'class': 'Stop', 'confidence': 0.98, 'bbox': [100, 50, 150, 100]},
    {'class': 'Speed limit 50', 'confidence': 0.85, 'bbox': [200, 60, 260, 120]}
]
image = cv2.imread('result.jpg')

entry_id = manager.add_entry(detections, image, source='camera')

# 3. Filter entries
camera_entries = manager.get_by_source('camera')
recent = manager.get_recent(20)
today = manager.get_today()

# 4. Sort entries
sorted_entries = manager.sort_entries(camera_entries, sort_by='most_detections')

# 5. Get statistics
stats = manager.get_statistics()
print(f"Total captures: {stats['total_captures']}")
print(f"Top class: {stats['top_classes'][0]['class']}")

# 6. Export to CSV
manager.export_to_csv('history_export.csv')

# 7. Delete entry
manager.delete_entry(entry_id, delete_files=True)

# 8. Clear all
manager.clear(delete_files=True)

# 9. Cleanup orphaned files
removed_count, removed_size_mb = manager.cleanup_orphaned_images()
print(f"Cleaned up {removed_count} files ({removed_size_mb:.2f} MB)")
"""