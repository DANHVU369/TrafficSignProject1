"""
Main Window - Traffic Sign Detection Desktop App
Updated with new design system
"""

import sys
import os
import logging
from pathlib import Path

from PyQt5.QtWidgets import (
    QMainWindow, QTabWidget, QStatusBar, QAction,
    QMessageBox, QFileDialog
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt

# Import tabs
from ui.home_tab import HomeTab
from ui.upload_tab import UploadTab
from ui.snapshot_tab import SnapshotTab
from ui.webcam_tab import LocalCamTab
from ui.statistics_tab import StatisticsTab
from ui.history_tab import HistoryTab
from ui.batch_tools_tab import BatchToolsTab

# Import core
from core.detector import YOLODetector
from core.history import HistoryManager

# Import styles - UPDATED
from ui.styles import (
    Colors,
    StyleSheets,
    Fonts,
    Spacing,
    Typography,
    get_application_stylesheet,
    apply_shadow
)

# Setup logger
logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """
    Main Application Window - Tab-based Interface

    Layout:
    ┌─────────────────────────────────────────┐
    │ Traffic Sign Detection - Desktop        │
    ├─────────────────────────────────────────┤
    │ 📁 File  👁️ View  ❓ Help              │  ← Menu bar
    ├─────────────────────────────────────────┤
    │ [📤] [📸] [📹] [📊] [📜]                │  ← Tabs
    ├─────────────────────────────────────────┤
    │                                         │
    │          [TAB CONTENT]                  │
    │                                         │
    ├─────────────────────────────────────────┤
    │ Status: Ready | Model: Loaded           │  ← Status bar
    └─────────────────────────────────────────┘
    """

    def __init__(self):
        super().__init__()

        # Window setup
        self.setWindowTitle("Traffic Sign Detection System - Desktop")
        self.setGeometry(100, 100, 1400, 900)
        self.setMinimumSize(1024, 768)  # NEW: Set minimum size

        logger.info("Initializing Main Window...")

        # =============================================
        # INITIALIZE CORE COMPONENTS
        # =============================================
        self.detector = YOLODetector()
        self.history_manager = HistoryManager()

        # =============================================
        # SETUP UI
        # =============================================
        self.init_ui()
        self.create_menu_bar()
        self.create_status_bar()

        # =============================================
        # CONNECT SIGNALS
        # =============================================
        self.connect_signals()

        # =============================================
        # LOAD MODEL
        # =============================================
        self.load_model()

        # =============================================
        # LOAD INITIAL HISTORY
        # =============================================
        try:
            self.history_tab.load_history()
            logger.info("Initial history loaded")
        except Exception as e:
            logger.error(f"Failed to load initial history: {e}")

        # =============================================
        # SETUP KEYBOARD SHORTCUTS
        # =============================================
        self.setup_shortcuts()


    def init_ui(self):
        """Initialize user interface with tab system"""

        # =============================================
        # CENTRAL TAB WIDGET
        # =============================================
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet(StyleSheets.tab_widget())
        self.tab_widget.setFont(Fonts.body())  # UPDATED

        # =============================================
        # CREATE TABS
        # =============================================
        logger.info("Creating tabs...")

        self.home_tab = HomeTab(self.detector, self.history_manager, self)
        self.upload_tab = UploadTab(self.detector, self)
        self.snapshot_tab = SnapshotTab(self.detector, self)
        self.local_cam_tab = LocalCamTab(self.detector, self)
        self.statistics_tab = StatisticsTab(self.detector, self)
        self.history_tab = HistoryTab(self.history_manager, self)
        self.batch_tools_tab = BatchToolsTab(self.detector, self)

        # =============================================
        # ADD TABS
        # =============================================
        self.tab_widget.addTab(self.home_tab, "Home")
        self.tab_widget.addTab(self.upload_tab, "Upload")
        self.tab_widget.addTab(self.snapshot_tab, "Snapshot")
        self.tab_widget.addTab(self.local_cam_tab, "Local Camera")
        self.tab_widget.addTab(self.batch_tools_tab, "Batch Tools")
        self.tab_widget.addTab(self.statistics_tab, "Statistics")
        self.tab_widget.addTab(self.history_tab, "History")

        # =============================================
        # SET TOOLTIPS
        # =============================================
        self.tab_widget.setTabToolTip(0, "Trang chu - Dashboard va Quick Actions")
        self.tab_widget.setTabToolTip(1, "Upload anh tu may tinh hoac dung demo images")
        self.tab_widget.setTabToolTip(2, "Chup anh 1 lan tu camera")
        self.tab_widget.setTabToolTip(3, "Live detection voi camera local - auto-capture thong minh")
        self.tab_widget.setTabToolTip(4, "Batch folder, Video viewer, Accuracy calculator")
        self.tab_widget.setTabToolTip(5, "Xem thong ke model va 43 classes")
        self.tab_widget.setTabToolTip(6, "Xem lich su captures voi filter/sort")

        # Set as central widget
        self.setCentralWidget(self.tab_widget)

        logger.info("UI initialized successfully")


    def create_menu_bar(self):
        """Create menu bar with shortcuts"""

        menubar = self.menuBar()
        menubar.setStyleSheet(StyleSheets.menu_bar())

        # =============================================
        # FILE MENU
        # =============================================
        file_menu = menubar.addMenu("📁 File")

        # Open image
        open_action = QAction("📂 Open Image...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.setStatusTip("Mở ảnh và chuyển đến Upload tab")
        open_action.triggered.connect(self.open_image_file)

        # Open demo folder
        demo_action = QAction("🎨 Open Demo Folder", self)
        demo_action.setStatusTip("Mở thư mục demo_images/")
        demo_action.triggered.connect(self.open_demo_folder)

        file_menu.addAction(open_action)
        file_menu.addAction(demo_action)
        file_menu.addSeparator()

        # Quit
        quit_action = QAction("❌ Quit", self)
        quit_action.setShortcut("Ctrl+Q")
        quit_action.setStatusTip("Thoát ứng dụng")
        quit_action.triggered.connect(self.close)

        file_menu.addAction(quit_action)

        # =============================================
        # VIEW MENU
        # =============================================
        view_menu = menubar.addMenu("👁️ View")

        # Tab shortcuts
        tab_home = QAction("🏠 Home Tab", self)
        tab_home.setShortcut("Ctrl+H")
        tab_home.triggered.connect(lambda: self.switch_tab(0))

        tab_upload = QAction("📤 Upload Tab", self)
        tab_upload.setShortcut("Ctrl+1")
        tab_upload.triggered.connect(lambda: self.switch_tab(1))

        tab_snapshot = QAction("📸 Snapshot Tab", self)
        tab_snapshot.setShortcut("Ctrl+2")
        tab_snapshot.triggered.connect(lambda: self.switch_tab(2))

        tab_webcam = QAction("📹 Local Camera Tab", self)
        tab_webcam.setShortcut("Ctrl+3")
        tab_webcam.triggered.connect(lambda: self.switch_tab(3))

        tab_stats = QAction("📊 Statistics Tab", self)
        tab_stats.setShortcut("Ctrl+4")
        tab_stats.triggered.connect(lambda: self.switch_tab(4))

        tab_history = QAction("📜 History Tab", self)
        tab_history.setShortcut("Ctrl+5")
        tab_history.triggered.connect(lambda: self.switch_tab(5))

        view_menu.addAction(tab_home)
        view_menu.addAction(tab_upload)
        view_menu.addAction(tab_snapshot)
        view_menu.addAction(tab_webcam)
        view_menu.addAction(tab_stats)
        view_menu.addAction(tab_history)
        view_menu.addSeparator()

        # Refresh history
        refresh_action = QAction("🔄 Refresh History", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self.refresh_history)
        view_menu.addAction(refresh_action)

        # =============================================
        # HELP MENU
        # =============================================
        help_menu = menubar.addMenu("❓ Help")

        # About
        about_action = QAction("ℹ️ About", self)
        about_action.setStatusTip("Thông tin về ứng dụng")
        about_action.triggered.connect(self.show_about)

        # Documentation
        docs_action = QAction("📖 Documentation", self)
        docs_action.triggered.connect(self.show_documentation)

        help_menu.addAction(about_action)
        help_menu.addAction(docs_action)


    def create_status_bar(self):
        """Create status bar"""

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.setStyleSheet(StyleSheets.status_bar())
        self.status_bar.showMessage("Sẵn sàng")


    def connect_signals(self):
        """Connect all tab signals to main window"""

        logger.info("Connecting signals...")

        # =============================================
        # HOME TAB → NAVIGATION
        # =============================================
        self.home_tab.navigate_to_tab.connect(self.switch_tab)

        # =============================================
        # TAB WIDGET - AUTO STOP CAMERA ON TAB CHANGE
        # =============================================
        self.tab_widget.currentChanged.connect(self.on_tab_changed)

        # =============================================
        # UPLOAD TAB → HISTORY
        # =============================================
        self.upload_tab.detection_completed.connect(
            self.on_upload_detection
        )

        # =============================================
        # SNAPSHOT TAB → HISTORY
        # =============================================
        self.snapshot_tab.snapshot_captured.connect(
            self.on_snapshot_captured
        )

        # =============================================
        # WEBCAM TAB → HISTORY
        # =============================================
        self.local_cam_tab.capture_saved.connect(
            self.on_localcam_capture
        )

        self.local_cam_tab.webcam_started.connect(
            lambda: self.status_bar.showMessage("📹 Camera đang chạy...")
        )

        self.local_cam_tab.webcam_stopped.connect(
            lambda: self.status_bar.showMessage("⏹️ Camera đã dừng")
        )

        # =============================================
        # HISTORY TAB
        # =============================================
        self.history_tab.history_cleared.connect(
            self.on_history_cleared
        )

        self.history_tab.entry_deleted.connect(
            self.on_entry_deleted
        )

        logger.info("All signals connected")


    def load_model(self):
        """Load YOLO model"""

        logger.info("Loading YOLO model...")
        self.status_bar.showMessage("⏳ Đang load model...")

        success = self.detector.load_model()

        if success:
            self.status_bar.showMessage("✅ Model loaded: mAP50 99.34%", 5000)
            logger.info("Model loaded successfully")
        else:
            self.status_bar.showMessage("❌ Lỗi load model", 5000)
            logger.error("Failed to load model")
            QMessageBox.critical(
                self,
                "Lỗi",
                "Không thể load model YOLO!\n\nKiểm tra: runs/detect/train/weights/best.pt"
            )


    # =================================================
    # SIGNAL HANDLERS
    # =================================================

    def on_upload_detection(self, data):
        """
        Handle upload detection completed

        Args:
            data: dict with keys:
                - source: 'upload'
                - detections: list of detection dicts
                - image: annotated image (numpy array BGR)
                - time: inference time (ms)
        """
        try:
            # Add to history
            entry_id = self.history_manager.add_entry(
                detections=data['detections'],
                image=data['image'],
                source='upload'
            )

            if entry_id:
                # Refresh history tab
                self.history_tab.refresh()

                # Update status bar
                num_det = len(data['detections'])
                time_ms = data['time']
                self.status_bar.showMessage(
                    f"✅ Upload: {num_det} detections | {time_ms:.0f}ms",
                    3000
                )

                logger.info(f"Upload: {num_det} detections, entry_id={entry_id}")
            else:
                logger.error("Failed to add upload entry to history")

        except Exception as e:
            logger.error(f"Error in on_upload_detection: {e}")
            self.status_bar.showMessage(f"❌ Lỗi: {str(e)}", 3000)


    def on_snapshot_captured(self, data):
        """
        Handle snapshot captured

        Args:
            data: dict with keys:
                - source: 'snapshot'
                - detections: list of detection dicts
                - image: annotated image (numpy array BGR)
                - time: inference time (ms)
                - confidence: threshold used
        """
        try:
            # Add to history
            entry_id = self.history_manager.add_entry(
                detections=data['detections'],
                image=data['image'],
                source='snapshot'
            )

            if entry_id:
                # Refresh history
                self.history_tab.refresh()

                # Status
                num_det = len(data['detections'])
                time_ms = data['time']
                self.status_bar.showMessage(
                    f"✅ Snapshot: {num_det} detections | {time_ms:.0f}ms",
                    3000
                )

                logger.info(f"Snapshot: {num_det} detections, entry_id={entry_id}")
            else:
                logger.error("Failed to add snapshot entry to history")

        except Exception as e:
            logger.error(f"Error in on_snapshot_captured: {e}")
            self.status_bar.showMessage(f"❌ Lỗi: {str(e)}", 3000)


    def on_localcam_capture(self, filename, detections, annotated):
        """
        Handle local camera capture saved

        Args:
            filename: Path to saved file
            detections: List of detection dicts
            annotated: Annotated frame (BGR numpy array)
        """
        try:
            logger.debug(f"on_webcam_capture called: {filename}, {len(detections)} detections")

            # Add to history manager
            entry_id = self.history_manager.add_entry(
                detections=detections,
                image=annotated,
                source='camera',
                image_path=filename  # Reuse saved file
            )

            if entry_id:
                # Refresh history tab
                self.history_tab.refresh()

                # Status with detection count
                num_det = len(detections)
                self.status_bar.showMessage(
                    f"✅ Camera: {num_det} detections",
                    2000
                )

                logger.info(f"Local camera capture: {num_det} detections, entry_id={entry_id}")
            else:
                logger.error("Failed to add webcam entry to history")
                self.status_bar.showMessage("⚠️ Lưu vào history thất bại", 2000)

        except Exception as e:
            logger.error(f"Error in on_localcam_capture: {e}", exc_info=True)
            self.status_bar.showMessage(f"❌ Lỗi camera: {str(e)}", 3000)


    def on_history_cleared(self):
        """Handle history cleared"""
        self.status_bar.showMessage("🗑️ Đã xóa toàn bộ lịch sử", 3000)
        logger.info("History cleared by user")


    def on_entry_deleted(self, entry_id):
        """
        Handle single entry deleted

        Args:
            entry_id: Entry UUID that was deleted
        """
        self.status_bar.showMessage(f"🗑️ Đã xóa entry", 2000)
        logger.info(f"Entry deleted: {entry_id}")


    def on_tab_changed(self, index):
        """
        Handle tab change - AUTO STOP CAMERA
        
        Tự động tắt camera khi chuyển sang tab khác để tiết kiệm tài nguyên
        
        Args:
            index: New tab index
        """
        tab_names = ["Home", "Upload", "Snapshot", "Local Camera", "Batch Tools", "Statistics", "History"]
        if 0 <= index < len(tab_names):
            logger.info(f"Tab changed to: {tab_names[index]} (index={index})")
        else:
            logger.info(f"Tab changed to index={index}")
        
        # =============================================
        # REFRESH HOME TAB STATS WHEN NAVIGATING TO IT
        # =============================================
        if index == 0:  # Home tab
            try:
                self.home_tab.refresh_stats()
            except Exception as e:
                logger.error(f"Error refreshing home stats: {e}")
        
        # =============================================
        # TẮT LOCAL CAMERA NẾU ĐANG CHẠY
        # =============================================
        if index != 3:  # Not Local Camera tab (index shifted by 1 due to Home)
            if hasattr(self.local_cam_tab, 'is_running') and self.local_cam_tab.is_running:
                logger.info("Auto-stopping local camera (tab changed)")
                self.local_cam_tab.stop_camera()
                self.status_bar.showMessage("⏹️ Đã tắt camera tự động", 2000)
        
        # =============================================
        # TẮT SNAPSHOT CAMERA NẾU ĐANG MỞ
        # =============================================
        if index != 2:  # Not Snapshot tab (index shifted by 1 due to Home)
            if hasattr(self.snapshot_tab, 'camera_active') and self.snapshot_tab.camera_active:
                logger.info("Auto-closing snapshot camera (tab changed)")
                self.snapshot_tab.close_camera()
                self.status_bar.showMessage("⏹️ Đã tắt camera snapshot tự động", 2000)


    # =================================================
    # MENU ACTIONS
    # =================================================

    def open_image_file(self):
        """Open image via file dialog → go to upload tab"""

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn ảnh",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.jfif *.webp)"
        )

        if file_path:
            # Switch to upload tab (index 1 now due to Home tab)
            self.tab_widget.setCurrentIndex(1)

            # Process image
            self.upload_tab.process_image(file_path)

            self.status_bar.showMessage(f"📂 Đã mở: {file_path}", 3000)
            logger.info(f"Opened image: {file_path}")


    def open_demo_folder(self):
        """Open demo_images folder in file explorer"""
        import subprocess
        import platform

        demo_path = "demo_images"

        # Create if not exists
        if not os.path.exists(demo_path):
            os.makedirs(demo_path)
            QMessageBox.information(
                self,
                "Thông báo",
                f"Đã tạo thư mục: {demo_path}\n\n"
                "Đặt ảnh demo vào đây để sử dụng trong Upload tab."
            )

        # Open in file explorer
        try:
            if platform.system() == 'Windows':
                os.startfile(demo_path)
            elif platform.system() == 'Darwin':  # macOS
                subprocess.Popen(['open', demo_path])
            else:  # Linux
                subprocess.Popen(['xdg-open', demo_path])

            logger.info(f"Opened demo folder: {demo_path}")

        except Exception as e:
            QMessageBox.warning(
                self,
                "Lỗi",
                f"Không thể mở thư mục:\n{str(e)}"
            )
            logger.error(f"Failed to open demo folder: {e}")


    def switch_tab(self, index):
        """
        Switch to tab by index

        Args:
            index: Tab index (0-5)
        """
        if 0 <= index < self.tab_widget.count():
            self.tab_widget.setCurrentIndex(index)

            tab_names = ["Home", "Upload", "Snapshot", "Webcam", "Statistics", "History"]
            self.status_bar.showMessage(f"🔀 Chuyển đến: {tab_names[index]}", 2000)
            logger.debug(f"Switched to tab: {tab_names[index]}")


    def refresh_history(self):
        """Refresh history tab"""
        try:
            self.history_tab.refresh()
            self.status_bar.showMessage("🔄 Đã refresh history", 2000)
            logger.info("History refreshed manually")
        except Exception as e:
            logger.error(f"Failed to refresh history: {e}")
            self.status_bar.showMessage("❌ Lỗi refresh", 2000)


    def show_about(self):
        """Show about dialog - UPDATED with new design"""

        QMessageBox.about(
            self,
            "About Traffic Sign Detection",
            f"""
            <div style='text-align: center; font-family: {Typography.FONT_FAMILY};'>
                <h2 style='color: {Colors.PRIMARY}; margin-bottom: 10px;'>
                     Traffic Sign Detection System
                </h2>
                <p style='font-size: {Typography.SIZE_BASE}px; margin: 5px 0;'>
                    <b>Version:</b> 2.0.0 (Local Desktop)
                </p>
                <p style='font-size: {Typography.SIZE_BASE}px; margin: 5px 0;'>
                    <b>Model:</b> YOLOv8n
                </p>
                <p style='font-size: {Typography.SIZE_BASE}px; margin: 5px 0;'>
                    <b>mAP50:</b> <span style='color: {Colors.SUCCESS};'>99.34%</span>
                </p>
                <p style='font-size: {Typography.SIZE_BASE}px; margin: 5px 0;'>
                    <b>Dataset:</b> GTSRB (43 classes)
                </p>
                <hr style='margin: 15px 0; border: 1px solid {Colors.BORDER};'>
                <p style='font-size: {Typography.SIZE_BASE}px; margin: 5px 0;'>
                    <b>Sinh viên:</b> Vũ Công Danh
                </p>
                <p style='font-size: {Typography.SIZE_BASE}px; margin: 5px 0;'>
                    <b>MSSV:</b> 96264
                </p>
                <p style='font-size: {Typography.SIZE_BASE}px; margin: 5px 0;'>
                    <b>Lớp:</b> CNT63CL
                </p>
                <p style='font-size: {Typography.SIZE_BASE}px; margin: 5px 0;'>
                    <b>Trường:</b> Đại học Hàng Hải Việt Nam
                </p>
                <hr style='margin: 15px 0; border: 1px solid {Colors.BORDER};'>
                <p style='font-size: {Typography.SIZE_SM}px; color: {Colors.TEXT_SECONDARY};'>
                    Giảng viên hướng dẫn: Nguyễn Hữu Tuân
                </p>
            </div>
            """
        )


    def show_documentation(self):
        """Show documentation - Using absolute path"""

        # Đường dẫn tuyệt đối
        readme_path = r"C:\Users\Admin\Desktop\TrafficSignProject\local_app\resources\README_LOCAL.md"

        # Kiểm tra file có tồn tại không
        if os.path.exists(readme_path):
            import subprocess
            import platform

            try:
                if platform.system() == 'Windows':
                    os.startfile(readme_path)
                elif platform.system() == 'Darwin':  # macOS
                    subprocess.Popen(['open', readme_path])
                else:  # Linux
                    subprocess.Popen(['xdg-open', readme_path])

                self.status_bar.showMessage("📖 Đã mở README_LOCAL.md", 2000)
                logger.info(f"Opened documentation: {readme_path}")

            except Exception as e:
                QMessageBox.warning(
                    self,
                    "Lỗi",
                    f"Không thể mở file:\n{str(e)}"
                )
                logger.error(f"Failed to open README: {e}")
        else:
            QMessageBox.critical(
                self,
                "Lỗi - File Không Tìm Thấy",
                f"File README_LOCAL.md không tồn tại tại:\n\n"
                f"{readme_path}\n\n"
                f"Vui lòng đảm bảo file đã được đặt đúng vị trí."
            )
            logger.error(f"README file not found at: {readme_path}")
    # =================================================
    # CLEANUP
    # =================================================

    def closeEvent(self, event):
        """
        Handle window close event

        Args:
            event: QCloseEvent
        """
        logger.info("Close event triggered")

        # =============================================
        # CHECK LOCAL CAMERA RUNNING
        # =============================================
        if hasattr(self.local_cam_tab, 'is_running') and self.local_cam_tab.is_running:
            reply = QMessageBox.question(
                self,
                "Xác nhận",
                "Camera đang chạy. Bạn có chắc muốn thoát?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )

            if reply == QMessageBox.No:
                event.ignore()
                return

            # Stop camera
            logger.info("Stopping local camera before exit...")
            self.local_cam_tab.stop_camera()

        # =============================================
        # CHECK SNAPSHOT CAMERA
        # =============================================
        if hasattr(self.snapshot_tab, 'camera_active') and self.snapshot_tab.camera_active:
            logger.info("Closing snapshot camera...")
            self.snapshot_tab.close_camera()

        # =============================================
        # CLEANUP
        # =============================================
        try:
            # Give threads time to cleanup
            import time
            time.sleep(0.1)

            logger.info("Application closed successfully")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")

        # Accept close event
        event.accept()

    def setup_shortcuts(self):
        """Setup keyboard shortcuts cho ung dung"""
        from PyQt5.QtWidgets import QShortcut
        from PyQt5.QtGui import QKeySequence
        
        # F5 - Chup anh (Snapshot tab)
        self.shortcut_capture = QShortcut(QKeySequence('F5'), self)
        self.shortcut_capture.activated.connect(self.on_shortcut_capture)
        
        # ESC - Dung camera
        self.shortcut_stop = QShortcut(QKeySequence('Escape'), self)
        self.shortcut_stop.activated.connect(self.on_shortcut_stop_camera)
        
        # Ctrl+S - Luu ket qua
        self.shortcut_save = QShortcut(QKeySequence('Ctrl+S'), self)
        self.shortcut_save.activated.connect(self.on_shortcut_save)
        
        logger.info("Keyboard shortcuts initialized: F5=Capture, ESC=Stop, Ctrl+S=Save")
    
    def on_shortcut_capture(self):
        """Xu ly phim tat F5 - Chup anh"""
        current_index = self.tab_widget.currentIndex()
        
        # Neu dang o Snapshot tab
        if current_index == 2:  # Snapshot
            if hasattr(self.snapshot_tab, 'capture_snapshot'):
                self.snapshot_tab.capture_snapshot()
                self.statusBar().showMessage("Da chup anh tu Snapshot!", 2000)
        # Neu dang o Local Camera tab
        elif current_index == 3:  # Local Camera
            if hasattr(self.local_cam_tab, 'manual_capture'):
                self.local_cam_tab.manual_capture()
                self.statusBar().showMessage("Da chup anh tu Camera!", 2000)
        else:
            self.statusBar().showMessage("F5: Chuyen sang tab Snapshot hoac Camera de chup", 2000)
    
    def on_shortcut_stop_camera(self):
        """Xu ly phim tat ESC - Dung camera"""
        current_index = self.tab_widget.currentIndex()
        
        # Dung camera o Snapshot tab
        if current_index == 2:  # Snapshot
            if hasattr(self.snapshot_tab, 'close_camera'):
                self.snapshot_tab.close_camera()
                self.statusBar().showMessage("Da dung camera Snapshot", 2000)
        # Dung camera o Local Camera tab
        elif current_index == 3:  # Local Camera
            if hasattr(self.local_cam_tab, 'stop_camera'):
                self.local_cam_tab.stop_camera()
                self.statusBar().showMessage("Da dung Local Camera", 2000)
    
    def on_shortcut_save(self):
        """Xu ly phim tat Ctrl+S - Luu ket qua"""
        self.statusBar().showMessage("Ctrl+S: Dang luu...", 1000)
        # TODO: Implement save logic based on current tab


# =====================================================
# END OF FILE
# =====================================================