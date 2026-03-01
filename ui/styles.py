"""
Enhanced Styles Module for Traffic Sign Detection App
Modern, clean, and maintainable design system
Version: 2.1 — compatibility fixes
"""

from PyQt5.QtWidgets import QGraphicsDropShadowEffect
from PyQt5.QtGui import QColor, QFont

# ===================================================
# COLOR SYSTEM - Modern & Professional
# ===================================================

class Colors:
    """
    Simplified color palette with semantic naming
    Based on modern design principles
    """

    # ========== PRIMARY COLORS ==========
    PRIMARY = "#2563eb"          # Blue 600 - Main brand color
    PRIMARY_LIGHT = "#3b82f6"    # Blue 500 - Hover states
    PRIMARY_DARK = "#1e40af"     # Blue 700 - Active states
    PRIMARY_BG = "#eff6ff"       # Blue 50 - Light backgrounds

    # ========== SEMANTIC COLORS ==========
    SUCCESS = "#10b981"          # Green 500 - Success states
    SUCCESS_LIGHT = "#34d399"    # Green 400 - Hover
    SUCCESS_BG = "#d1fae5"       # Green 100 - Backgrounds

    WARNING = "#f59e0b"          # Amber 500 - Warning states
    WARNING_LIGHT = "#fbbf24"    # Amber 400 - Hover
    WARNING_BG = "#fef3c7"       # Amber 100 - Backgrounds

    DANGER = "#ef4444"           # Red 500 - Error states
    DANGER_LIGHT = "#f87171"     # Red 400 - Hover
    DANGER_BG = "#fee2e2"        # Red 100 - Backgrounds

    INFO = "#06b6d4"             # Cyan 500 - Info states
    INFO_LIGHT = "#22d3ee"       # Cyan 400 - Hover
    INFO_BG = "#cffafe"          # Cyan 100 - Backgrounds

    # ========== NEUTRAL COLORS ==========
    WHITE = "#ffffff"
    BLACK = "#000000"

    GRAY_50 = "#f9fafb"          # Lightest gray - Backgrounds
    GRAY_100 = "#f3f4f6"         # Light gray - Hover backgrounds
    GRAY_200 = "#e5e7eb"         # Border color
    GRAY_300 = "#d1d5db"         # Disabled borders
    GRAY_400 = "#9ca3af"         # Placeholder text
    GRAY_500 = "#6b7280"         # Secondary text
    GRAY_600 = "#4b5563"         # Primary text
    GRAY_700 = "#374151"         # Headings
    GRAY_800 = "#1f2937"         # Dark text
    GRAY_900 = "#111827"         # Darkest text

    # ========== SEMANTIC ALIASES ==========
    BG_PRIMARY = GRAY_50         # Main background
    BG_SECONDARY = WHITE         # Card backgrounds

    TEXT_PRIMARY = GRAY_800      # Main text
    TEXT_SECONDARY = GRAY_600    # Secondary text
    TEXT_TERTIARY = GRAY_500     # Tertiary text (timestamps, etc.)
    TEXT_DISABLED = GRAY_400     # Disabled text
    TEXT_WHITE = WHITE           # White text on dark backgrounds

    BORDER = GRAY_200            # Default borders
    BORDER_LIGHT = GRAY_100      # Light borders
    BORDER_DARK = GRAY_300       # Emphasized borders
    
    # ========== ACCENT COLORS ==========
    ACCENT = "#7C3AED"           # Purple - Accent color for gradients

    # ========== SPECIAL ==========
    SHADOW = "rgba(0, 0, 0, 0.1)"
    OVERLAY = "rgba(0, 0, 0, 0.5)"

    # -------------------------
    # Backwards-compat aliases
    # (some widgets referenced these older names)
    # -------------------------
    PRIMARY_START = PRIMARY_LIGHT
    PRIMARY_MAIN = PRIMARY

    LIGHT = GRAY_200
    GRAY_LIGHT = GRAY_100
    GRAY = GRAY_500
    DARK_LIGHT = GRAY_300
    LIGHT_BORDER = BORDER_LIGHT

    BG_DARK = GRAY_900
    BG_PRIMARY_DARK = PRIMARY_DARK

    DARK = GRAY_800


# ===================================================
# TYPOGRAPHY SYSTEM
# ===================================================

class Typography:
    """
    Standardized typography scale
    """

    # Font families
    FONT_FAMILY = "Segoe UI, Arial, sans-serif"
    FONT_MONO = "Consolas, Courier New, monospace"

    # Font sizes (in pixels)
    SIZE_XS = 10
    SIZE_SM = 11
    SIZE_BASE = 13
    SIZE_LG = 16
    SIZE_XL = 20
    SIZE_2XL = 24
    SIZE_3XL = 30
    SIZE_MD = 12


    # Font weights
    WEIGHT_NORMAL = 400
    WEIGHT_MEDIUM = 500
    WEIGHT_SEMIBOLD = 600
    WEIGHT_BOLD = 700

    # Line heights
    LINE_HEIGHT_TIGHT = 1.25
    LINE_HEIGHT_NORMAL = 1.5
    LINE_HEIGHT_RELAXED = 1.75


class Fonts:
    """Font helper functions (backwards compatible with size=..., bold=True)"""

    @staticmethod
    def get(size=Typography.SIZE_BASE, weight=Typography.WEIGHT_NORMAL, family=Typography.FONT_FAMILY, bold=False):
        """
        Create QFont with specified properties.
        Params:
            size: font size in px (int)
            weight: numeric weight (use Typography constants)
            family: font family string
            bold: if True, force bold weight
        """
        if bold:
            weight = Typography.WEIGHT_BOLD
        font = QFont(family, int(size))
        font.setWeight(weight)
        return font

    @staticmethod
    def heading(size=Typography.SIZE_XL, bold=True):
        """Heading font (bold by default)"""
        return Fonts.get(size=size, bold=bold)

    # alias 'header' used in some widgets (backwards compat)
    @staticmethod
    def header(size=Typography.SIZE_XL, bold=True):
        return Fonts.heading(size=size, bold=bold)

    @staticmethod
    def body(size=Typography.SIZE_BASE, bold=False):
        """Body text font"""
        return Fonts.get(size=size, bold=bold)

    @staticmethod
    def small(size=Typography.SIZE_SM, bold=False):
        """Small text font"""
        return Fonts.get(size=size, bold=bold)

    @staticmethod
    def mono(size=Typography.SIZE_SM, bold=False):
        """Monospace font for code"""
        return Fonts.get(size=size, bold=bold, family=Typography.FONT_MONO)

    @staticmethod
    def metric(size=Typography.SIZE_2XL, bold=True):
        """Large metric numbers"""
        return Fonts.get(size=size, bold=bold)


# ===================================================
# SPACING SYSTEM
# ===================================================

class Spacing:
    """Consistent spacing scale"""
    XS = 4
    SM = 8
    BASE = 12
    MD = 16
    LG = 20
    XL = 24
    XXL = 32


# ===================================================
# COMPONENT STYLESHEETS
# ===================================================

class StyleSheets:
    """Pre-built stylesheets for common components"""

    # ========== BUTTONS ==========

    @staticmethod
    def button_base(height=40):
        """Base button style"""
        return f"""
            QPushButton {{
                border: none;
                border-radius: 8px;
                padding: 0 {Spacing.MD}px;
                font-family: {Typography.FONT_FAMILY};
                font-size: {Typography.SIZE_BASE}px;
                font-weight: {Typography.WEIGHT_SEMIBOLD};
                min-height: {height}px;
            }}
            QPushButton:disabled {{
                background-color: {Colors.GRAY_200};
                color: {Colors.TEXT_DISABLED};
                
            }}
        """

    @staticmethod
    def button_primary(height=40):
        """Primary action button"""
        return f"""
            {StyleSheets.button_base(height)}
            QPushButton {{
                background-color: {Colors.PRIMARY};
                color: {Colors.TEXT_WHITE};
            }}
            QPushButton:hover {{
                background-color: {Colors.PRIMARY_LIGHT};
            }}
            QPushButton:pressed {{
                background-color: {Colors.PRIMARY_DARK};
            }}
        """

    @staticmethod
    def button_success(height=40):
        """Success button"""
        return f"""
            {StyleSheets.button_base(height)}
            QPushButton {{
                background-color: {Colors.SUCCESS};
                color: {Colors.TEXT_WHITE};
            }}
            QPushButton:hover {{
                background-color: {Colors.SUCCESS_LIGHT};
            }}
            QPushButton:pressed {{
                background-color: #059669;
            }}
        """

    @staticmethod
    def button_danger(height=40):
        """Danger/delete button"""
        return f"""
            {StyleSheets.button_base(height)}
            QPushButton {{
                background-color: {Colors.DANGER};
                color: {Colors.TEXT_WHITE};
            }}
            QPushButton:hover {{
                background-color: {Colors.DANGER_LIGHT};
            }}
            QPushButton:pressed {{
                background-color: #dc2626;
            }}
        """

    @staticmethod
    def button_secondary(height=40):
        """Secondary button (outlined)"""
        return f"""
            QPushButton {{
                background-color: {Colors.WHITE};
                color: {Colors.TEXT_PRIMARY};
                border: 2px solid {Colors.BORDER_DARK};
                border-radius: 8px;
                padding: 0 {Spacing.MD}px;
                font-family: {Typography.FONT_FAMILY};
                font-size: {Typography.SIZE_BASE}px;
                font-weight: {Typography.WEIGHT_SEMIBOLD};
                min-height: {height}px;
            }}
            QPushButton:hover {{
                background-color: {Colors.GRAY_50};
                border-color: {Colors.PRIMARY};
                color: {Colors.PRIMARY};
            }}
            QPushButton:pressed {{
                background-color: {Colors.GRAY_100};
            }}
            QPushButton:disabled {{
                background-color: {Colors.GRAY_100};
                border-color: {Colors.GRAY_200};
                color: {Colors.TEXT_DISABLED};
            }}
        """

    @staticmethod
    def button_info(height=40):
        """Info / neutral button (cyan) - compatibility helper"""
        return f"""
            {StyleSheets.button_base(height)}
            QPushButton {{
                background-color: {Colors.INFO};
                color: {Colors.TEXT_WHITE};
            }}
            QPushButton:hover {{
                background-color: {Colors.INFO_LIGHT};
            }}
            QPushButton:pressed {{
                background-color: {Colors.INFO};
            }}
        """

    @staticmethod
    def button_warning(height=40):
        """Warning-style button (amber) - optional helper"""
        return f"""
            {StyleSheets.button_base(height)}
            QPushButton {{
                background-color: {Colors.WARNING};
                color: {Colors.TEXT_WHITE};
            }}
            QPushButton:hover {{
                background-color: {Colors.WARNING_LIGHT};
            }}
            QPushButton:pressed {{
                background-color: {Colors.WARNING};
            }}
        """

    # ========== CARDS ==========

    @staticmethod
    def card():
        """Standard card container"""
        return f"""
            QWidget {{
                background-color: {Colors.BG_SECONDARY};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: {Spacing.MD}px;
            }}
        """

    @staticmethod
    def card_hover():
        """Card with hover effect"""
        return f"""
            QWidget {{
                background-color: {Colors.BG_SECONDARY};
                border: 2px solid {Colors.BORDER};
                border-radius: 12px;
                padding: {Spacing.MD}px;
            }}
            QWidget:hover {{
                border-color: {Colors.PRIMARY};
                background-color: {Colors.PRIMARY_BG};
            }}
        """

    @staticmethod
    def metric_card():
        """Metric display card"""
        return f"""
            QWidget {{
                background-color: {Colors.BG_SECONDARY};
                border: 1px solid {Colors.BORDER};
                border-radius: 10px;
                padding: {Spacing.LG}px;
            }}
        """

    # ========== GROUPBOX ==========

    @staticmethod
    def groupbox():
        """Styled QGroupBox"""
        return f"""
            QGroupBox {{
                background-color: {Colors.BG_SECONDARY};
                border: 1px solid {Colors.BORDER};
                border-radius: 10px;
                margin-top: {Spacing.MD}px;
                padding: {Spacing.MD}px;
                font-family: {Typography.FONT_FAMILY};
                font-size: {Typography.SIZE_BASE}px;
                font-weight: {Typography.WEIGHT_SEMIBOLD};
                color: {Colors.TEXT_PRIMARY};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: {Spacing.XS}px {Spacing.BASE}px;
                background-color: {Colors.BG_SECONDARY};
                color: {Colors.TEXT_PRIMARY};
            }}
        """

    # ========== LABELS ==========

    @staticmethod
    def header_label():
        """Page header label"""
        return f"""
            QLabel {{
                background-color: {Colors.PRIMARY};
                color: {Colors.TEXT_WHITE};
                border-radius: 10px;
                padding: {Spacing.MD}px;
                font-family: {Typography.FONT_FAMILY};
                font-size: {Typography.SIZE_XL}px;
                font-weight: {Typography.WEIGHT_BOLD};
            }}
        """

    @staticmethod
    def camera_display():
        """Camera/image display label"""
        return f"""
            QLabel {{
                background-color: {Colors.GRAY_900};
                border: 3px solid {Colors.BORDER_DARK};
                border-radius: 10px;
                color: {Colors.TEXT_WHITE};
                font-size: {Typography.SIZE_LG}px;
                font-weight: {Typography.WEIGHT_SEMIBOLD};
            }}
        """

    # ========== INPUTS ==========

    @staticmethod
    def slider():
        """Styled QSlider"""
        return f"""
            QSlider::groove:horizontal {{
                border: 1px solid {Colors.BORDER};
                height: 6px;
                background: {Colors.GRAY_200};
                border-radius: 3px;
            }}
            QSlider::handle:horizontal {{
                background: {Colors.PRIMARY};
                border: 2px solid {Colors.WHITE};
                width: 18px;
                height: 18px;
                margin: -7px 0;
                border-radius: 9px;
            }}
            QSlider::handle:horizontal:hover {{
                background: {Colors.PRIMARY_LIGHT};
            }}
            QSlider::sub-page:horizontal {{
                background: {Colors.PRIMARY};
                border-radius: 3px;
            }}
        """

    @staticmethod
    def checkbox():
        """Styled QCheckBox"""
        return f"""
            QCheckBox {{
                color: {Colors.TEXT_PRIMARY};
                font-size: {Typography.SIZE_BASE}px;
                spacing: {Spacing.SM}px;
            }}
            QCheckBox::indicator {{
                width: 20px;
                height: 20px;
                border-radius: 4px;
                border: 2px solid {Colors.BORDER_DARK};
                background-color: {Colors.WHITE};
            }}
            QCheckBox::indicator:checked {{
                background-color: {Colors.PRIMARY};
                border: 2px solid {Colors.PRIMARY};
                image: url(none);
            }}
            QCheckBox::indicator:checked:hover {{
                background-color: {Colors.PRIMARY_LIGHT};
            }}
            QCheckBox::indicator:hover {{
                border: 2px solid {Colors.PRIMARY};
            }}
        """

    @staticmethod
    def combobox():
        """Styled QComboBox"""
        return f"""
            QComboBox {{
                background-color: {Colors.WHITE};
                border: 2px solid {Colors.BORDER};
                border-radius: 8px;
                padding: {Spacing.SM}px {Spacing.BASE}px;
                font-size: {Typography.SIZE_BASE}px;
                min-height: 36px;
            }}
            QComboBox:hover {{
                border-color: {Colors.PRIMARY};
            }}
            QComboBox::drop-down {{
                border: none;
                width: 30px;
            }}
            QComboBox::down-arrow {{
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid {Colors.TEXT_PRIMARY};
            }}
            QComboBox QAbstractItemView {{
                background-color: {Colors.WHITE};
                border: 2px solid {Colors.BORDER};
                border-radius: 8px;
                selection-background-color: {Colors.PRIMARY_BG};
                selection-color: {Colors.PRIMARY};
            }}
        """

    # ========== TEXT WIDGETS ==========

    @staticmethod
    def text_edit():
        """Styled QTextEdit"""
        return f"""
            QTextEdit {{
                background-color: {Colors.GRAY_50};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: {Spacing.BASE}px;
                font-family: {Typography.FONT_MONO};
                font-size: {Typography.SIZE_SM}px;
                color: {Colors.TEXT_PRIMARY};
            }}
        """

    @staticmethod
    def list_widget():
        """Styled QListWidget"""
        return f"""
            QListWidget {{
                background-color: {Colors.GRAY_50};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: {Spacing.XS}px;
            }}
            QListWidget::item {{
                padding: {Spacing.BASE}px;
                border-radius: 6px;
                margin: {Spacing.XS}px 0;
            }}
            QListWidget::item:selected {{
                background-color: {Colors.PRIMARY};
                color: {Colors.TEXT_WHITE};
            }}
            QListWidget::item:hover {{
                background-color: {Colors.PRIMARY_BG};
            }}
        """

    # ========== TABS ==========

    @staticmethod
    def tab_widget():
        """Styled QTabWidget"""
        return f"""
            QTabWidget::pane {{
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                background-color: {Colors.BG_SECONDARY};
                top: -1px;
            }}
            QTabBar::tab {{
                background: {Colors.GRAY_100};
                color: {Colors.TEXT_SECONDARY};
                border: none;
                padding: {Spacing.SM}px {Spacing.XXL}px;
                margin-right: {Spacing.XS}px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                font-weight: {Typography.WEIGHT_SEMIBOLD};
                font-size: {Typography.SIZE_BASE}px;
                min-width: 100px;
            }}
            QTabBar::tab:selected {{
                background: {Colors.PRIMARY};
                color: {Colors.TEXT_WHITE};
            }}
            QTabBar::tab:hover:!selected {{
                background-color: {Colors.PRIMARY_BG};
                color: {Colors.PRIMARY};
            }}
        """

    # ========== STATUS & MENU BAR ==========

    @staticmethod
    def status_bar():
        """Styled QStatusBar"""
        return f"""
            QStatusBar {{
                background-color: {Colors.PRIMARY};
                color: {Colors.TEXT_WHITE};
                font-weight: {Typography.WEIGHT_SEMIBOLD};
                padding: {Spacing.SM}px;
            }}
            QStatusBar::item {{
                border: none;
            }}
        """

    @staticmethod
    def menu_bar():
        """Styled QMenuBar"""
        return f"""
            QMenuBar {{
                background-color: {Colors.WHITE};
                color: {Colors.TEXT_PRIMARY};
                padding: {Spacing.XS}px;
                border-bottom: 1px solid {Colors.BORDER};
            }}
            QMenuBar::item {{
                padding: {Spacing.SM}px {Spacing.MD}px;
                background: transparent;
                border-radius: 6px;
            }}
            QMenuBar::item:selected {{
                background: {Colors.PRIMARY_BG};
                color: {Colors.PRIMARY};
            }}
            QMenu {{
                background-color: {Colors.WHITE};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: {Spacing.XS}px;
            }}
            QMenu::item {{
                padding: {Spacing.BASE}px {Spacing.XL}px;
                border-radius: 6px;
            }}
            QMenu::item:selected {{
                background-color: {Colors.PRIMARY};
                color: {Colors.TEXT_WHITE};
            }}
        """

    # ========== PROGRESS BAR ==========

    @staticmethod
    def progress_bar():
        """Styled QProgressBar"""
        return f"""
            QProgressBar {{
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                background-color: {Colors.GRAY_100};
                text-align: center;
                height: 24px;
                font-weight: {Typography.WEIGHT_SEMIBOLD};
            }}
            QProgressBar::chunk {{
                background-color: {Colors.PRIMARY};
                border-radius: 7px;
            }}
        """


# ===================================================
# GLOBAL APPLICATION STYLESHEET
# ===================================================

def get_application_stylesheet():
    """
    Complete application stylesheet
    Apply to QApplication for global styling
    """
    return f"""
        /* Global Widget Defaults */
        QWidget {{
            font-family: {Typography.FONT_FAMILY};
            font-size: {Typography.SIZE_BASE}px;
            color: {Colors.TEXT_PRIMARY};
        }}

        /* Main Window */
        QMainWindow {{
            background-color: {Colors.BG_PRIMARY};
        }}

        /* Tooltips */
        QToolTip {{
            background-color: {Colors.GRAY_800};
            color: {Colors.TEXT_WHITE};
            border: 1px solid {Colors.GRAY_700};
            border-radius: 6px;
            padding: {Spacing.SM}px {Spacing.BASE}px;
            font-size: {Typography.SIZE_SM}px;
        }}

        /* Scrollbars - Vertical */
        QScrollBar:vertical {{
            background-color: {Colors.GRAY_100};
            width: 12px;
            border-radius: 6px;
            margin: 0;
        }}
        QScrollBar::handle:vertical {{
            background-color: {Colors.GRAY_300};
            border-radius: 6px;
            min-height: 30px;
        }}
        QScrollBar::handle:vertical:hover {{
            background-color: {Colors.GRAY_400};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0px;
        }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
            background: none;
        }}

        /* Scrollbars - Horizontal */
        QScrollBar:horizontal {{
            background-color: {Colors.GRAY_100};
            height: 12px;
            border-radius: 6px;
            margin: 0;
        }}
        QScrollBar::handle:horizontal {{
            background-color: {Colors.GRAY_300};
            border-radius: 6px;
            min-width: 30px;
        }}
        QScrollBar::handle:horizontal:hover {{
            background-color: {Colors.GRAY_400};
        }}
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            width: 0px;
        }}
        QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
            background: none;
        }}
    """


# ===================================================
# UTILITY FUNCTIONS
# ===================================================

def apply_shadow(widget, blur=15, offset=(0, 4), color=Colors.SHADOW, opacity=None):
    """
    Apply drop shadow effect to widget

    Args:
        widget: QWidget to apply shadow
        blur: Blur radius (default: 15)
        offset: (x, y) offset tuple (default: (0, 4))
        color: Shadow color (hex or 'rgba(...)' string)
        opacity: Optional float 0.0-1.0 to override alpha channel (keeps color if None)
    """
    shadow = QGraphicsDropShadowEffect()
    shadow.setBlurRadius(blur)
    shadow.setXOffset(offset[0])
    shadow.setYOffset(offset[1])

    # Determine QColor and alpha
    qcolor = None
    try:
        if isinstance(color, str) and color.startswith('rgba'):
            # Extract rgba values from string like 'rgba(r, g, b, a)'
            import re
            match = re.match(r'rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)', color)
            if match:
                r, g, b, a = match.groups()
                qcolor = QColor(int(r), int(g), int(b))
                # If caller provided opacity override, use it; otherwise use parsed alpha
                qcolor.setAlphaF(float(opacity) if opacity is not None else float(a))
            else:
                qcolor = QColor(Colors.SHADOW)
                if opacity is not None:
                    qcolor.setAlphaF(float(opacity))
        else:
            # color could be a hex string like '#rrggbb' or named color
            qcolor = QColor(color)
            if opacity is not None:
                # setAlphaF expects 0.0-1.0
                try:
                    qcolor.setAlphaF(float(opacity))
                except Exception:
                    pass
    except Exception:
        # fallback
        qcolor = QColor(Colors.SHADOW)
        if opacity is not None:
            try:
                qcolor.setAlphaF(float(opacity))
            except Exception:
                pass

    shadow.setColor(qcolor)
    widget.setGraphicsEffect(shadow)


def create_badge_style(bg_color, text_color):
    """
    Create badge/pill style

    Args:
        bg_color: Background color
        text_color: Text color

    Returns:
        CSS string for badge
    """
    return f"""
        QLabel {{
            background-color: {bg_color};
            color: {text_color};
            border-radius: 12px;
            padding: {Spacing.XS}px {Spacing.BASE}px;
            font-size: {Typography.SIZE_SM}px;
            font-weight: {Typography.WEIGHT_SEMIBOLD};
        }}
    """


# ===================================================
# USAGE EXAMPLES & DOCUMENTATION
# ===================================================

"""
USAGE GUIDE:

1. IMPORT:
   from ui.styles import Colors, StyleSheets, Fonts, Spacing, get_application_stylesheet

2. APPLY GLOBAL STYLESHEET:
   app = QApplication(sys.argv)
   app.setStyleSheet(get_application_stylesheet())

3. USE COMPONENT STYLES:
   button = QPushButton("Click Me")
   button.setStyleSheet(StyleSheets.button_primary())

4. USE COLORS:
   label.setStyleSheet(f"background-color: {Colors.PRIMARY}; color: {Colors.TEXT_WHITE};")

5. USE FONTS:
   label.setFont(Fonts.heading(size=20))

6. USE SPACING:
   layout.setSpacing(Spacing.MD)
   layout.setContentsMargins(Spacing.LG, Spacing.LG, Spacing.LG, Spacing.LG)

7. APPLY SHADOWS:
   from ui.styles import apply_shadow
   apply_shadow(card_widget, blur=10, offset=(0, 2))

NOTES:
- The module includes a few "compatibility helpers" (aliases) to avoid having to change many widgets.
- Qt will still warn "Unknown property cursor" if other files include `cursor:` in their QSS strings; that's harmless — to fully remove it you'd need to remove `cursor:` usage in those files and set cursor via Python (widget.setCursor(Qt.PointingHandCursor)).
"""
