"""
config.py
---------
Central configuration file for the AI Virtual Drawing Board.

Edit the values in this file to change camera settings, detection
sensitivity, gesture thresholds, brush options, UI colors/text, and
author information. No other file should need to be touched to
change basic behavior.
"""

import os

# --------------------------------------------------------------------------
# AUTHOR INFORMATION
# --------------------------------------------------------------------------
AUTHOR_NAME = "Zafir Khan"
AUTHOR_EMAIL = "2008zafirkhan@gmail.com"
AUTHOR_LINKEDIN = "https://www.linkedin.com/in/zafir-khan-0b2098423/"

# --------------------------------------------------------------------------
# CAMERA SETTINGS
# --------------------------------------------------------------------------
CAMERA_INDEX = 0          # Change if you have multiple cameras (0, 1, 2, ...)
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
FLIP_CAMERA = True        # Mirror the camera feed (recommended for drawing apps)

# --------------------------------------------------------------------------
# MEDIAPIPE HAND DETECTION SETTINGS
# --------------------------------------------------------------------------
MAX_NUM_HANDS = 1
MIN_DETECTION_CONFIDENCE = 0.7
MIN_TRACKING_CONFIDENCE = 0.6
MODEL_COMPLEXITY = 1

# --------------------------------------------------------------------------
# GESTURE THRESHOLDS
# --------------------------------------------------------------------------
# Distance (in pixels, relative to the frame) below which the thumb tip and
# index fingertip are considered to be "pinching".
PINCH_THRESHOLD = 40

# Fraction of a finger's length used to decide if a finger is "up" or "down".
FINGER_UP_RATIO = 0.6

# Number of frames a gesture must be held before it is accepted. This
# reduces accidental drawing / mode switches caused by momentary noise.
GESTURE_HOLD_FRAMES = 3

# --------------------------------------------------------------------------
# COORDINATE SMOOTHING
# --------------------------------------------------------------------------
# Exponential smoothing factor between 0 and 1.
# Higher = smoother but slightly more "laggy" strokes.
# Lower  = more responsive but slightly more jittery strokes.
SMOOTHING_FACTOR = 0.55

# Minimum pixel distance the fingertip must move before a new point is
# registered. Helps prevent jitter from creating tiny zig-zag strokes.
MIN_MOVEMENT_THRESHOLD = 2

# --------------------------------------------------------------------------
# BRUSH SETTINGS
# --------------------------------------------------------------------------
DEFAULT_BRUSH_THICKNESS = 8
MIN_BRUSH_THICKNESS = 2
MAX_BRUSH_THICKNESS = 40
BRUSH_THICKNESS_STEP = 2

ERASER_THICKNESS = 40

# Available brush colors: name -> BGR tuple (OpenCV uses BGR, not RGB)
COLORS = {
    "BLUE":   (255, 100, 0),
    "GREEN":  (0, 200, 0),
    "RED":    (0, 0, 255),
    "YELLOW": (0, 220, 255),
    "WHITE":  (255, 255, 255),
    "PURPLE": (200, 0, 150),
}
DEFAULT_COLOR_NAME = "BLUE"

# --------------------------------------------------------------------------
# CANVAS SETTINGS
# --------------------------------------------------------------------------
CANVAS_BACKGROUND_COLOR = (0, 0, 0)     # Black canvas (BGR)
CANVAS_BLEND_WITH_CAMERA = True         # Overlay canvas strokes on webcam feed
MAX_UNDO_STEPS = 20

# --------------------------------------------------------------------------
# SAVE SETTINGS
# --------------------------------------------------------------------------
SAVE_DIRECTORY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saved_drawings")
SAVE_FILENAME_PREFIX = "drawing"
SAVE_FILE_EXTENSION = ".png"
SAVE_ONLY_CANVAS = True   # True: save the drawing only. False: save canvas + camera composite.

# --------------------------------------------------------------------------
# UI COLORS / TEXT (Dark, professional theme)
# --------------------------------------------------------------------------
UI_PANEL_COLOR = (30, 30, 30)          # Dark grey side panel background
UI_PANEL_BORDER_COLOR = (70, 70, 70)
UI_TEXT_PRIMARY = (235, 235, 235)
UI_TEXT_SECONDARY = (160, 160, 160)
UI_ACCENT_COLOR = (255, 140, 0)        # Amber/orange accent
UI_SUCCESS_COLOR = (0, 200, 120)
UI_WARNING_COLOR = (0, 165, 255)
UI_ERROR_COLOR = (60, 60, 220)

UI_PANEL_WIDTH = 300
FONT = "FONT_HERSHEY_SIMPLEX"          # Resolved via cv2 in main.py
FONT_SCALE_TITLE = 0.75
FONT_SCALE_NORMAL = 0.5
FONT_SCALE_SMALL = 0.45

APP_TITLE = "AI VIRTUAL DRAWING BOARD"

MSG_NO_HAND = "Show your hand to the camera"
MSG_CAMERA_FAIL = "Unable to access webcam. Please check your camera connection and permissions."

# --------------------------------------------------------------------------
# KEYBOARD CONTROLS (for reference; handled in main.py)
# --------------------------------------------------------------------------
KEY_QUIT = "q"
KEY_CLEAR = "c"
KEY_SAVE = "s"
KEY_UNDO = "u"
KEY_ERASER_TOGGLE = "e"
KEY_INCREASE_THICKNESS = "+"
KEY_DECREASE_THICKNESS = "-"
