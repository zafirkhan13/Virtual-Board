"""
drawing_board.py
------------------
Owns the virtual canvas: drawing strokes, brush color/thickness,
eraser mode, clearing, undo history, and saving the final image to
disk. This module has no knowledge of hand tracking or gestures; it
only exposes simple drawing operations that main.py calls based on
the current gesture mode.
"""

import os
from collections import deque
from datetime import datetime

import cv2
import numpy as np

import config


class DrawingBoard:
    def __init__(self, width, height):
        self.width = width
        self.height = height

        self.canvas = np.zeros((height, width, 3), dtype=np.uint8)
        self.canvas[:] = config.CANVAS_BACKGROUND_COLOR

        self.current_color_name = config.DEFAULT_COLOR_NAME
        self.current_thickness = config.DEFAULT_BRUSH_THICKNESS
        self.eraser_mode = False

        self._undo_stack = deque(maxlen=config.MAX_UNDO_STEPS)
        self._stroke_in_progress = False

        os.makedirs(config.SAVE_DIRECTORY, exist_ok=True)

    # ------------------------------------------------------------------
    # Stroke drawing
    # ------------------------------------------------------------------
    def begin_stroke(self):
        """
        Call once at the moment a new stroke starts (i.e. when the mode
        transitions into "draw"). Saves a snapshot of the canvas so the
        whole stroke can be undone as a single action.
        """
        if not self._stroke_in_progress:
            self._push_undo_snapshot()
            self._stroke_in_progress = True

    def end_stroke(self):
        """Call when the mode leaves 'draw' (pen lifted)."""
        self._stroke_in_progress = False

    def draw_line(self, point_a, point_b):
        """
        Draws a line segment between two points on the canvas using the
        current brush color/thickness, or the background color if the
        eraser is active.
        """
        if point_a is None or point_b is None:
            return

        if self.eraser_mode:
            color = config.CANVAS_BACKGROUND_COLOR
            thickness = config.ERASER_THICKNESS
        else:
            color = config.COLORS[self.current_color_name]
            thickness = self.current_thickness

        cv2.line(self.canvas, point_a, point_b, color, thickness, lineType=cv2.LINE_AA)

    # ------------------------------------------------------------------
    # Brush / eraser controls
    # ------------------------------------------------------------------
    def set_color(self, color_name):
        if color_name in config.COLORS:
            self.current_color_name = color_name
            self.eraser_mode = False

    def cycle_color(self):
        names = list(config.COLORS.keys())
        idx = names.index(self.current_color_name)
        self.current_color_name = names[(idx + 1) % len(names)]
        self.eraser_mode = False

    def increase_thickness(self):
        self.current_thickness = min(
            config.MAX_BRUSH_THICKNESS,
            self.current_thickness + config.BRUSH_THICKNESS_STEP,
        )

    def decrease_thickness(self):
        self.current_thickness = max(
            config.MIN_BRUSH_THICKNESS,
            self.current_thickness - config.BRUSH_THICKNESS_STEP,
        )

    def toggle_eraser(self):
        self.eraser_mode = not self.eraser_mode

    def enable_eraser(self):
        self.eraser_mode = True

    # ------------------------------------------------------------------
    # Clear / undo
    # ------------------------------------------------------------------
    def clear(self):
        self._push_undo_snapshot()
        self.canvas[:] = config.CANVAS_BACKGROUND_COLOR

    def _push_undo_snapshot(self):
        self._undo_stack.append(self.canvas.copy())

    def undo(self):
        if self._undo_stack:
            self.canvas = self._undo_stack.pop()
            return True
        return False

    # ------------------------------------------------------------------
    # Compositing / saving
    # ------------------------------------------------------------------
    def overlay_on_frame(self, frame):
        """
        Blends the canvas on top of the given camera frame so drawn
        strokes appear over the live webcam feed, using a mask so only
        drawn (non-background) pixels are composited.
        """
        if not config.CANVAS_BLEND_WITH_CAMERA:
            return frame

        gray = cv2.cvtColor(self.canvas, cv2.COLOR_BGR2GRAY)
        _, mask = cv2.threshold(gray, 10, 255, cv2.THRESH_BINARY)
        mask_inv = cv2.bitwise_not(mask)

        background = cv2.bitwise_and(frame, frame, mask=mask_inv)
        foreground = cv2.bitwise_and(self.canvas, self.canvas, mask=mask)
        return cv2.add(background, foreground)

    def save(self, camera_frame=None):
        """
        Saves the current drawing to config.SAVE_DIRECTORY as a PNG file
        with a timestamped filename. Returns the saved file path.

        If config.SAVE_ONLY_CANVAS is False and a camera_frame is
        provided, the composited (canvas + camera) image is saved
        instead of the canvas alone.
        """
        os.makedirs(config.SAVE_DIRECTORY, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{config.SAVE_FILENAME_PREFIX}_{timestamp}{config.SAVE_FILE_EXTENSION}"
        filepath = os.path.join(config.SAVE_DIRECTORY, filename)

        if config.SAVE_ONLY_CANVAS or camera_frame is None:
            image_to_save = self.canvas
        else:
            image_to_save = self.overlay_on_frame(camera_frame)

        cv2.imwrite(filepath, image_to_save)
        return filepath
