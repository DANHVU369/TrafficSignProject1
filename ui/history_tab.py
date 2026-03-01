"""
History Tab - Lịch sử captures với grid view
Updated with new design system
Features: Filter, sort, view, delete, export, stats
"""

import logging
import os

import cv2
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QScrollArea, QGridLayout, QFrame,
    QMessageBox, QFileDialog
)
from PyQt5.QtCore import Qt, pyqtSignal

# Import new styles
from ui.styles import (
    Colors,
    StyleSheets,
    Fonts,
    Spacing,
    Typography,
    apply_shadow
)

# Import custom widgets
from ui.widgets.history_card import HistoryCard
from ui.widgets.session_stat_card import SessionStatsRow
from ui.widgets.image_viewer import ImageViewerDialog

# Setup logger
logger = logging.getLogger(__name__)


class EmptyHistoryWidget(QWidget):
    """Widget displayed when history is empty"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup UI"""
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(Spacing.LG)
        
        # Icon
        icon_label = QLabel("📭")
        icon_label.setFont(Fonts.metric(Typography.SIZE_3XL))
        icon_label.setAlignment(Qt.AlignCenter)
        
        # Title
        title = QLabel("Chưa có lịch sử")
        title.setFont(Fonts.heading(Typography.SIZE_XL))
        title.setStyleSheet(f"color: {Colors.TEXT_PRIMARY};")
        title.setAlignment(Qt.AlignCenter)
        
        # Description
        desc = QLabel(
            "Lịch sử captures sẽ xuất hiện ở đây\n\n"
            "Hãy thử:\n"
            "• Upload ảnh trong Upload Tab\n"
            "• Chụp ảnh trong Snapshot Tab\n"
            "• Bật webcam trong Webcam Tab"
        )
        desc.setFont(Fonts.body())
        desc.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        
        layout.addWidget(icon_label)
        layout.addWidget(title)
        layout.addWidget(desc)
        
        self.setLayout(layout)


class LoadingHistoryWidget(QWidget):
    """Widget displayed while loading history"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup UI"""
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)
        
        label = QLabel("⏳ Đang tải lịch sử...")
        label.setFont(Fonts.heading(Typography.SIZE_LG))
        label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        label.setAlignment(Qt.AlignCenter)
        
        layout.addWidget(label)
        self.setLayout(layout)


class FilterPanel(QFrame):
    """Filter and action panel"""
    
    # Signals
    filter_changed = pyqtSignal(str)
    sort_changed = pyqtSignal(str)
    clear_all_clicked = pyqtSignal()
    export_clicked = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.apply_styles()
    
    def setup_ui(self):
        """Setup UI"""
        layout = QHBoxLayout()
        layout.setContentsMargins(Spacing.SM, Spacing.SM, Spacing.SM, Spacing.SM)
        layout.setSpacing(Spacing.XS)
        
        # Filter combo (compact)
        from PyQt5.QtWidgets import QComboBox
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["Tất cả", "Camera", "Upload", "Snapshot"])
        self.filter_combo.setStyleSheet(StyleSheets.combobox())
        self.filter_combo.setMinimumWidth(100)
        self.filter_combo.setMaximumWidth(120)
        self.filter_combo.currentIndexChanged.connect(self.on_filter_changed)
        
        # Sort combo (compact)
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["Mới nhất", "Cũ nhất", "Nhiều detection"])
        self.sort_combo.setStyleSheet(StyleSheets.combobox())
        self.sort_combo.setMinimumWidth(100)
        self.sort_combo.setMaximumWidth(140)
        self.sort_combo.currentIndexChanged.connect(self.on_sort_changed)
        
        # Export button (compact)
        btn_export = QPushButton("📥 CSV")
        btn_export.setMinimumHeight(32)
        btn_export.setMaximumWidth(80)
        btn_export.setStyleSheet(StyleSheets.button_secondary(32))
        btn_export.clicked.connect(self.export_clicked.emit)
        
        # Clear button (compact)
        btn_clear = QPushButton("🗑️ Xóa")
        btn_clear.setMinimumHeight(32)
        btn_clear.setMaximumWidth(70)
        btn_clear.setStyleSheet(StyleSheets.button_danger(32))
        btn_clear.clicked.connect(self.clear_all_clicked.emit)
        
        layout.addWidget(self.filter_combo)
        layout.addWidget(self.sort_combo)
        layout.addStretch()
        layout.addWidget(btn_export)
        layout.addWidget(btn_clear)
        
        self.setLayout(layout)
    
    def apply_styles(self):
        """Apply styles"""
        self.setStyleSheet(f"""
            FilterPanel {{
                background-color: {Colors.BG_SECONDARY};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
            }}
        """)
    
    def on_filter_changed(self, index):
        """Handle filter change"""
        filter_map = {0: 'all', 1: 'camera', 2: 'upload', 3: 'snapshot'}
        self.filter_changed.emit(filter_map.get(index, 'all'))
    
    def on_sort_changed(self, index):
        """Handle sort change"""
        sort_map = {0: 'newest', 1: 'oldest', 2: 'most_detections'}
        self.sort_changed.emit(sort_map.get(index, 'newest'))


class HistoryTab(QWidget):
    """
    History Tab - Full-featured history viewer
    
    Layout:
    ┌───────────────────────────────────────┐
    │ 📜 LỊCH SỬ CAPTURES                   │
    ├───────────────────────────────────────┤
    │ Session Stats (4 cards)               │
    │ [47 Total] [15 Cam] [10 Upl] [22 Snap]│
    ├───────────────────────────────────────┤
    │ [Filter Panel] [Export] [Clear]       │
    ├───────────────────────────────────────┤
    │ Scroll Area - Grid View (4 columns)   │
    │  ┌───┐ ┌───┐ ┌───┐ ┌───┐             │
    │  │IMG│ │IMG│ │IMG│ │IMG│             │
    │  └───┘ └───┘ └───┘ └───┘             │
    │  ... (scrollable)                     │
    ├───────────────────────────────────────┤
    │ [Load More] or [End of History]       │
    └───────────────────────────────────────┘
    """
    
    # Signals
    history_updated = pyqtSignal()
    history_cleared = pyqtSignal()
    entry_deleted = pyqtSignal(str)
    entry_viewed = pyqtSignal(dict)
    
    def __init__(self, history_manager, parent=None):
        """
        Initialize history tab
        
        Args:
            history_manager: HistoryManager instance
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.history_manager = history_manager
        
        # Current state
        self.current_filter = 'all'
        self.current_sort = 'newest'
        self.items_per_page = 20
        self.current_page = 0
        self.filtered_entries = []
        
        self.setup_ui()
        self.load_history()
        
        logger.info("HistoryTab initialized")
    
    def setup_ui(self):
        """Setup UI"""
        
        # Main layout
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(Spacing.SM, Spacing.SM, Spacing.SM, Spacing.SM)
        main_layout.setSpacing(Spacing.SM)
        
        # ========== HEADER (Compact) ==========
        header = QLabel("📜 LỊCH SỬ")
        header.setFont(Fonts.heading(Typography.SIZE_LG))
        header.setStyleSheet(f"""
            color: {Colors.TEXT_PRIMARY};
            font-weight: {Typography.WEIGHT_BOLD};
            padding: {Spacing.XS}px;
        """)
        header.setAlignment(Qt.AlignLeft)
        
        # ========== STATS + FILTER ROW (Combined) ==========
        top_row = QHBoxLayout()
        top_row.setSpacing(Spacing.SM)
        
        # Stats (compact)
        self.stats_row = SessionStatsRow()
        self.stats_row.filter_clicked.connect(self.on_stat_card_clicked)
        
        # Filter panel (compact)
        self.filter_panel = FilterPanel()
        self.filter_panel.filter_changed.connect(self.on_filter_changed)
        self.filter_panel.sort_changed.connect(self.on_sort_changed)
        self.filter_panel.clear_all_clicked.connect(self.clear_all_history)
        self.filter_panel.export_clicked.connect(self.export_to_csv)
        
        top_row.addWidget(self.stats_row, stretch=3)
        top_row.addWidget(self.filter_panel, stretch=2)
        
        # ========== GRID CONTAINER ==========
        self.content_container = QFrame()
        self.content_layout = QVBoxLayout()
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_container.setLayout(self.content_layout)
        
        # Create scroll area for grid
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setMinimumHeight(500)  # Ensure minimum height
        self.scroll_area.setStyleSheet(f"""
            QScrollArea {{
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                background-color: {Colors.GRAY_50};
            }}
        """)
        
        # Grid widget
        self.grid_widget = QWidget()
        self.grid_layout = QGridLayout()
        self.grid_layout.setSpacing(Spacing.MD)
        self.grid_layout.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.grid_widget.setLayout(self.grid_layout)
        
        self.scroll_area.setWidget(self.grid_widget)
        
        # Add scroll to content
        self.content_layout.addWidget(self.scroll_area)
        
        # ========== LOAD MORE BUTTON ==========
        self.load_more_layout = QHBoxLayout()
        
        self.btn_load_more = QPushButton("⬇️ Load More")
        self.btn_load_more.setMinimumHeight(45)
        self.btn_load_more.setStyleSheet(StyleSheets.button_primary(45))
        self.btn_load_more.clicked.connect(self.load_more)
        self.btn_load_more.setVisible(False)
        
        self.end_label = QLabel("End of History")
        self.end_label.setFont(Fonts.body())
        self.end_label.setStyleSheet(f"""
            color: {Colors.TEXT_SECONDARY}; 
            padding: {Spacing.SM}px;
            font-weight: {Typography.WEIGHT_SEMIBOLD};
        """)
        self.end_label.setAlignment(Qt.AlignCenter)
        self.end_label.setVisible(False)
        
        self.load_more_layout.addStretch()
        self.load_more_layout.addWidget(self.btn_load_more)
        self.load_more_layout.addWidget(self.end_label)
        self.load_more_layout.addStretch()
        
        # Add to main
        main_layout.addWidget(header)
        main_layout.addLayout(top_row)
        main_layout.addWidget(self.content_container, stretch=1)  # Give max space to content
        main_layout.addLayout(self.load_more_layout)
        
        self.setLayout(main_layout)
    
    def load_history(self):
        """Load history from manager"""
        
        try:
            # Show loading state
            self.show_loading_state()
            
            # Get all entries
            all_entries = self.history_manager.get_all()
            
            if not all_entries:
                # Show empty state
                self.show_empty_state()
                self.update_stats()
                return
            
            # Apply filter
            self.filtered_entries = self.apply_filter(all_entries, self.current_filter)
            
            # Apply sort
            self.filtered_entries = self.history_manager.sort_entries(
                self.filtered_entries, 
                self.current_sort
            )
            
            # Reset page
            self.current_page = 0
            
            # Display first page
            self.display_entries()
            
            # Update stats
            self.update_stats()
            
            logger.info(f"Loaded {len(all_entries)} history entries")
            
        except Exception as e:
            logger.error(f"Error loading history: {e}", exc_info=True)
            self.show_error_state(str(e))
    
    def display_entries(self, append=False):
        """
        Display entries in grid
        
        Args:
            append: If True, append to existing grid. If False, clear and rebuild.
        """
        
        if not append:
            # Clear grid
            self.clear_grid()
        
        # Calculate range
        start_idx = self.current_page * self.items_per_page
        end_idx = start_idx + self.items_per_page
        
        entries_to_show = self.filtered_entries[start_idx:end_idx]
        
        if not entries_to_show:
            if not append:
                self.show_empty_state()
            return
        
        # Show scroll area
        if not self.scroll_area.isVisible():
            self.show_grid_view()
        
        # Add cards to grid (6 columns)
        COLUMNS = 6
        
        for idx, entry in enumerate(entries_to_show):
            card = HistoryCard(entry)
            card.view_clicked.connect(self.on_view_entry)
            card.delete_clicked.connect(self.on_delete_entry)
            
            # Calculate grid position
            if append:
                # Continue from where we left off
                existing_count = self.grid_layout.count()
                row = existing_count // COLUMNS
                col = existing_count % COLUMNS
            else:
                row = idx // COLUMNS
                col = idx % COLUMNS
            
            self.grid_layout.addWidget(card, row, col)
        
        # Update load more button
        total_shown = (self.current_page + 1) * self.items_per_page
        has_more = total_shown < len(self.filtered_entries)
        
        self.btn_load_more.setVisible(has_more)
        self.end_label.setVisible(not has_more and len(self.filtered_entries) > 0)
    
    def clear_grid(self):
        """Clear all cards from grid"""
        
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()
    
    def apply_filter(self, entries, filter_type):
        """
        Apply source filter to entries
        
        Args:
            entries: List of entries
            filter_type: 'all' | 'camera' | 'upload' | 'snapshot'
            
        Returns:
            Filtered entries
        """
        if filter_type == 'all':
            return entries
        else:
            return self.history_manager.get_by_source(filter_type)
    
    def update_stats(self):
        """Update statistics cards"""
        
        stats = self.history_manager.get_statistics()
        self.stats_row.update_stats(stats, animate=True)
    
    def refresh(self):
        """Refresh history display"""
        self.load_history()
        self.history_updated.emit()
    
    def on_filter_changed(self, filter_type):
        """Handle filter change"""
        
        self.current_filter = filter_type
        self.current_page = 0
        self.load_history()
        logger.debug(f"Filter changed to: {filter_type}")
    
    def on_sort_changed(self, sort_method):
        """Handle sort change"""
        
        self.current_sort = sort_method
        self.current_page = 0
        self.load_history()
        logger.debug(f"Sort changed to: {sort_method}")
    
    def on_stat_card_clicked(self, filter_type):
        """Handle stat card click - filter by that source"""
        
        # Map filter type to combo box index
        filter_map = {
            'all': 0,
            'camera': 1,
            'upload': 2,
            'snapshot': 3
        }
        
        if filter_type in filter_map:
            self.filter_panel.filter_combo.setCurrentIndex(filter_map[filter_type])
    
    def load_more(self):
        """Load next page of entries"""
        
        self.current_page += 1
        self.display_entries(append=True)
        logger.debug(f"Loaded page {self.current_page}")
    
    def on_view_entry(self, entry):
        """
        View entry in full screen
        
        Args:
            entry: History entry dict
        """
        try:
            # Load image
            image_path = entry.get('image_path', '')
            
            if not image_path or not os.path.exists(image_path):
                QMessageBox.warning(
                    self,
                    "Lỗi",
                    "Không tìm thấy ảnh!\n\nFile có thể đã bị xóa."
                )
                return
            
            # Load with OpenCV
            image = cv2.imread(image_path)
            
            if image is None:
                QMessageBox.warning(
                    self,
                    "Lỗi",
                    "Không thể đọc ảnh!"
                )
                return
            
            # Build title
            source = entry.get('source', 'Unknown').capitalize()
            num_det = entry.get('num_detections', 0)
            title = f"{source} - {num_det} detection{'s' if num_det != 1 else ''}"
            
            # Open viewer
            viewer = ImageViewerDialog(image, title, self)
            viewer.exec_()
            
            # Emit signal
            self.entry_viewed.emit(entry)
            
        except Exception as e:
            logger.error(f"Error viewing entry: {e}", exc_info=True)
            QMessageBox.critical(
                self,
                "Lỗi",
                f"Lỗi xem ảnh:\n{str(e)}"
            )
    
    def on_delete_entry(self, entry):
        """
        Delete entry
        
        Args:
            entry: History entry dict
        """
        try:
            # Delete from manager
            entry_id = entry.get('id')
            
            if not entry_id:
                return
            
            success = self.history_manager.delete_entry(entry_id, delete_files=True)
            
            if success:
                # Emit signal
                self.entry_deleted.emit(entry_id)
                
                # Refresh display
                self.refresh()
                
                QMessageBox.information(
                    self,
                    "Thành công",
                    "Đã xóa entry!"
                )
                
                logger.info(f"Deleted entry: {entry_id}")
            else:
                QMessageBox.warning(
                    self,
                    "Lỗi",
                    "Không thể xóa entry!"
                )
        
        except Exception as e:
            logger.error(f"Error deleting entry: {e}", exc_info=True)
            QMessageBox.critical(
                self,
                "Lỗi",
                f"Lỗi xóa entry:\n{str(e)}"
            )
    
    def clear_all_history(self):
        """Clear all history with confirmation"""
        
        # First confirmation
        reply1 = QMessageBox.question(
            self,
            "Xác nhận xóa",
            "⚠️ Bạn có CHẮC CHẮN muốn xóa toàn bộ lịch sử?\n\n"
            "Hành động này sẽ:\n"
            "• Xóa tất cả entries\n"
            "• Xóa tất cả ảnh captures\n"
            "• Xóa tất cả thumbnails\n\n"
            "KHÔNG THỂ HOÀN TÁC!",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply1 != QMessageBox.Yes:
            return
        
        # Second confirmation
        reply2 = QMessageBox.warning(
            self,
            "Xác nhận lần 2",
            "🚨 XÁC NHẬN LẦN CUỐI!\n\n"
            f"Sẽ xóa {len(self.history_manager.get_all())} entries.\n\n"
            "Tiếp tục?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply2 != QMessageBox.Yes:
            return
        
        try:
            # Clear history
            self.history_manager.clear(delete_files=True)
            
            # Emit signal
            self.history_cleared.emit()
            
            # Refresh
            self.refresh()
            
            QMessageBox.information(
                self,
                "Thành công",
                "✅ Đã xóa toàn bộ lịch sử!"
            )
            
            logger.info("Cleared all history")
        
        except Exception as e:
            logger.error(f"Error clearing history: {e}", exc_info=True)
            QMessageBox.critical(
                self,
                "Lỗi",
                f"Lỗi xóa lịch sử:\n{str(e)}"
            )
    
    def export_to_csv(self):
        """Export history to CSV"""
        
        from datetime import datetime
        
        # Check if has history
        if not self.history_manager.get_all():
            QMessageBox.information(
                self,
                "Thông báo",
                "Chưa có lịch sử để export!"
            )
            return
        
        # File save dialog
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        default_name = f"history_export_{timestamp}.csv"
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export History to CSV",
            default_name,
            "CSV Files (*.csv)"
        )
        
        if not file_path:
            return
        
        try:
            # Export
            success = self.history_manager.export_to_csv(file_path)
            
            if success:
                QMessageBox.information(
                    self,
                    "Thành công",
                    f"✅ Đã export lịch sử!\n\n{file_path}"
                )
                logger.info(f"Exported history to: {file_path}")
            else:
                QMessageBox.warning(
                    self,
                    "Lỗi",
                    "Không thể export CSV!"
                )
        
        except Exception as e:
            logger.error(f"Error exporting CSV: {e}", exc_info=True)
            QMessageBox.critical(
                self,
                "Lỗi",
                f"Lỗi export:\n{str(e)}"
            )
    
    # ========================================================================
    # STATE DISPLAY METHODS
    # ========================================================================
    
    def show_loading_state(self):
        """Show loading widget"""
        
        # Clear content
        self.clear_content()
        
        # Add loading widget
        loading = LoadingHistoryWidget()
        self.content_layout.addWidget(loading)
        
        # Hide buttons
        self.btn_load_more.setVisible(False)
        self.end_label.setVisible(False)
    
    def show_empty_state(self):
        """Show empty state widget"""
        
        # Clear content
        self.clear_content()
        
        # Add empty widget
        empty = EmptyHistoryWidget()
        self.content_layout.addWidget(empty)
        
        # Hide buttons
        self.btn_load_more.setVisible(False)
        self.end_label.setVisible(False)
    
    def show_error_state(self, error_msg):
        """Show error state"""
        
        # Clear content
        self.clear_content()
        
        # Create error widget
        error_widget = QWidget()
        error_layout = QVBoxLayout()
        error_layout.setAlignment(Qt.AlignCenter)
        error_layout.setSpacing(Spacing.MD)
        
        error_label = QLabel(f"❌ Lỗi tải lịch sử:\n\n{error_msg}")
        error_label.setFont(Fonts.heading(Typography.SIZE_LG))
        error_label.setStyleSheet(f"color: {Colors.DANGER};")
        error_label.setAlignment(Qt.AlignCenter)
        error_label.setWordWrap(True)
        
        retry_btn = QPushButton("🔄 Thử lại")
        retry_btn.setMinimumHeight(40)
        retry_btn.setStyleSheet(StyleSheets.button_primary(40))
        retry_btn.clicked.connect(self.load_history)
        
        error_layout.addWidget(error_label)
        error_layout.addWidget(retry_btn)
        error_widget.setLayout(error_layout)
        
        self.content_layout.addWidget(error_widget)
        
        # Hide buttons
        self.btn_load_more.setVisible(False)
        self.end_label.setVisible(False)
    
    def show_grid_view(self):
        """Show grid scroll area"""
        
        # Clear content
        self.clear_content()
        
        # Add scroll area back
        self.content_layout.addWidget(self.scroll_area)
    
    def clear_content(self):
        """Clear content container"""
        
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)


# =====================================================
# END OF FILE
# =====================================================