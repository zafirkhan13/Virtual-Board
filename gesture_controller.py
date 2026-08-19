"""
gesture_controller.py
----------------------
Interprets finger-state information from hand_detector.py into a
usable "mode" for the application, applies coordinate smoothing, and
detects the pinch gesture used for tool/color selection.

Modes:
    "draw"    -> only the index finger is up: draw on the canvas
    "select"  -> index + middle fingers are up: move without drawing,
                 used to hover over color/tool swatches
    "idle"    -> hand closed / no fingers up (or ambiguous): drawing
                 stops. This prevents accidental marks.

A simple frame-hold counter is used so that a gesture must be
sustained for a few consecutive frames before it changes the active
mode, which reduces flicker between modes caused by detection noise.
"""

import math

import config


class GestureController:
    def __init__(self):
        self._prev_smoothed_point = None
        self._current_mode = "idle"
        self._pending_mode = "idle"
        self._pending_mode_count = 0

        self._pinch_active_prev = False

    # ------------------------------------------------------------------
    # Mode detection
    # ------------------------------------------------------------------
    def _raw_mode_from_fingers(self, fingers):
        """Determines the raw (unfiltered) mode for the current frame."""
        if fingers is None:
            return "idle"

        index_up = fingers.get("index", False)
        middle_up = fingers.get("middle", False)
        ring_up = fingers.get("ring", False)
        pinky_up = fingers.get("pinky", False)

        if index_up and middle_up and not ring_up and not pinky_up:
            return "select"
        if index_up and not middle_up and not ring_up and not pinky_up:
            return "draw"
        return "idle"

    def update_mode(self, fingers):
        """
        Feeds the current frame's finger states through a hold-frame
        filter and returns the stabilized mode string:
        "draw", "select", or "idle".
        """
        raw_mode = self._raw_mode_from_fingers(fingers)

        if raw_mode == self._pending_mode:
            self._pending_mode_count += 1
        else:
            self._pending_mode = raw_mode
            self._pending_mode_count = 1

        if self._pending_mode_count >= config.GESTURE_HOLD_FRAMES:
            self._current_mode = self._pending_mode

        # If the hand disappears entirely, snap to idle immediately
        # instead of waiting for the hold-frame filter (safety measure).
        if fingers is None:
            self._current_mode = "idle"
            self._pending_mode = "idle"
            self._pending_mode_count = 0
            self._prev_smoothed_point = None

        return self._current_mode

    # ------------------------------------------------------------------
    # Coordinate smoothing
    # ------------------------------------------------------------------
    def smooth_point(self, raw_point):
        """
        Applies exponential smoothing to a raw (x, y) point using
        config.SMOOTHING_FACTOR. Returns the smoothed (x, y) tuple.

        If this is the first point after a gap (e.g. hand just
        re-appeared), it is returned as-is to avoid a large "jump"
        stroke from the previous position.
        """
        if raw_point is None:
            self._prev_smoothed_point = None
            return None

        if self._prev_smoothed_point is None:
            self._prev_smoothed_point = raw_point
            return raw_point

        alpha = config.SMOOTHING_FACTOR
        prev_x, prev_y = self._prev_smoothed_point
        raw_x, raw_y = raw_point

        smoothed_x = int(alpha * prev_x + (1 - alpha) * raw_x)
        smoothed_y = int(alpha * prev_y + (1 - alpha) * raw_y)

        self._prev_smoothed_point = (smoothed_x, smoothed_y)
        return (smoothed_x, smoothed_y)

    def reset_stroke(self):
        """Call this when a stroke ends (mode leaves 'draw') so the next
        stroke starts fresh instead of connecting to the old point."""
        self._prev_smoothed_point = None

    def moved_enough(self, point_a, point_b):
        """Returns True if the distance between two points exceeds the
        minimum-movement threshold, used to filter out jitter."""
        if point_a is None or point_b is None:
            return True
        dist = math.hypot(point_a[0] - point_b[0], point_a[1] - point_b[1])
        return dist >= config.MIN_MOVEMENT_THRESHOLD

    # ------------------------------------------------------------------
    # Pinch detection (used for selecting a color/tool while in "select")
    # ------------------------------------------------------------------
    def is_pinching(self, landmark_list, hand_detector):
        """
        Returns True if the thumb tip and index fingertip are within
        config.PINCH_THRESHOLD pixels of each other.
        """
        thumb_tip = hand_detector.get_finger_tip(landmark_list, "thumb")
        index_tip = hand_detector.get_finger_tip(landmark_list, "index")
        if thumb_tip is None or index_tip is None:
            return False

        dist = math.hypot(thumb_tip[0] - index_tip[0], thumb_tip[1] - index_tip[1])
        return dist <= config.PINCH_THRESHOLD

    def pinch_just_started(self, is_pinching_now):
        """
        Edge-detects the start of a pinch (returns True only on the frame
        the pinch begins), so a held pinch doesn't repeatedly trigger a
        selection every frame.
        """
        just_started = is_pinching_now and not self._pinch_active_prev
        self._pinch_active_prev = is_pinching_now
        return just_started
