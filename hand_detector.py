"""
hand_detector.py
-----------------
Wraps MediaPipe Hands to provide a simple interface for:
- Detecting a hand in a frame
- Drawing landmarks on the frame
- Extracting landmark pixel coordinates
- Determining which fingers are "up"

This module contains no drawing-board or gesture-decision logic;
it only reports raw hand/finger information back to the caller.
"""

import cv2
import mediapipe as mp

import config


class HandDetector:
    """Thin wrapper around mediapipe.solutions.hands.Hands."""

    # Landmark indices for fingertips and their corresponding PIP joints,
    # as defined by the MediaPipe Hands model.
    TIP_IDS = {
        "thumb": 4,
        "index": 8,
        "middle": 12,
        "ring": 16,
        "pinky": 20,
    }
    PIP_IDS = {
        "thumb": 2,
        "index": 6,
        "middle": 10,
        "ring": 14,
        "pinky": 18,
    }

    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_styles = mp.solutions.drawing_styles

        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=config.MAX_NUM_HANDS,
            model_complexity=config.MODEL_COMPLEXITY,
            min_detection_confidence=config.MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=config.MIN_TRACKING_CONFIDENCE,
        )

        self.results = None

    def find_hands(self, frame, draw=True):
        """
        Runs hand detection on a BGR frame.

        Returns the (optionally annotated) frame. Detection results are
        cached on self.results for use by get_landmark_positions().
        """
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb_frame.flags.writeable = False
        self.results = self.hands.process(rgb_frame)

        if self.results.multi_hand_landmarks and draw:
            for hand_landmarks in self.results.multi_hand_landmarks:
                self.mp_draw.draw_landmarks(
                    frame,
                    hand_landmarks,
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_styles.get_default_hand_landmarks_style(),
                    self.mp_styles.get_default_hand_connections_style(),
                )
        return frame

    def hand_detected(self):
        """Returns True if at least one hand was found in the last frame."""
        return bool(self.results and self.results.multi_hand_landmarks)

    def get_landmark_positions(self, frame, hand_index=0):
        """
        Returns a list of (id, x, y) pixel coordinates for the requested
        hand's 21 landmarks, or an empty list if no hand is detected.
        """
        landmark_list = []
        if not self.hand_detected():
            return landmark_list

        if hand_index >= len(self.results.multi_hand_landmarks):
            return landmark_list

        hand = self.results.multi_hand_landmarks[hand_index]
        h, w = frame.shape[:2]
        for lm_id, lm in enumerate(hand.landmark):
            cx, cy = int(lm.x * w), int(lm.y * h)
            landmark_list.append((lm_id, cx, cy))
        return landmark_list

    def fingers_up(self, landmark_list):
        """
        Given a landmark list from get_landmark_positions(), returns a dict:
            {"thumb": bool, "index": bool, "middle": bool,
             "ring": bool, "pinky": bool}
        indicating which fingers are extended.

        Uses simple y-coordinate (and x-coordinate for the thumb) comparison
        between each fingertip and its PIP joint, which is a standard,
        lightweight heuristic for this task.
        """
        fingers = {}
        if not landmark_list:
            return {"thumb": False, "index": False, "middle": False,
                    "ring": False, "pinky": False}

        points = {lm_id: (x, y) for lm_id, x, y in landmark_list}

        # Thumb: compare x-coordinates (thumb moves mostly horizontally).
        thumb_tip = points[self.TIP_IDS["thumb"]]
        thumb_ip = points[self.PIP_IDS["thumb"]]
        wrist = points[0]
        # If the thumb tip is farther from the wrist (in x) than the IP
        # joint, the thumb is considered extended. This works reasonably
        # for both left and right hands presented palm-forward.
        fingers["thumb"] = abs(thumb_tip[0] - wrist[0]) > abs(thumb_ip[0] - wrist[0])

        # Other fingers: tip above (smaller y) than PIP joint => extended.
        for finger in ("index", "middle", "ring", "pinky"):
            tip_y = points[self.TIP_IDS[finger]][1]
            pip_y = points[self.PIP_IDS[finger]][1]
            fingers[finger] = tip_y < pip_y

        return fingers

    def get_finger_tip(self, landmark_list, finger="index"):
        """Returns the (x, y) pixel position of a given fingertip, or None."""
        if not landmark_list:
            return None
        target_id = self.TIP_IDS.get(finger)
        for lm_id, x, y in landmark_list:
            if lm_id == target_id:
                return (x, y)
        return None

    def close(self):
        """Releases MediaPipe resources. Call once when shutting down."""
        self.hands.close()
