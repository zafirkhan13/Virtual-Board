"""
main.py
--------
AI Virtual Drawing Board Using Hand Gestures
Author: Zafir Khan (2008zafirkhan@gmail.com)
LinkedIn: https://www.linkedin.com/in/zafir-khan-0b2098423/

Application entry point. Handles:
- Webcam initialization and error handling
- The main real-time loop (capture -> detect -> gesture -> draw -> render)
- The on-screen color/tool palette and pinch-to-select interaction
- The dark, modern side-panel UI
- Keyboard controls (clear, save, undo, eraser, thickness, quit)

Run with:  python main.py
Quit with: press 'q'
"""

import os
import time

import cv2
import numpy as np

import config
from hand_detector import HandDetector
from gesture_controller import GestureController
from drawing_board import DrawingBoard


# ==========================================================================
# Palette (on-screen toolbar drawn over the top of the camera feed)
# ==========================================================================
PALETTE_HEIGHT = 70
PALETTE_MARGIN = 6


def build_palette(frame_width):
    """
    Builds the list of selectable tool regions shown along the top of the
    camera feed: one swatch per color, plus an ERASER swatch and a CLEAR
    swatch. Each entry is a dict with a name, type, color (if any) and a
    pixel rectangle (x1, y1, x2, y2).
    """
    color_names = list(config.COLORS.keys())
    items = [{"type": "color", "name": name} for name in color_names]
    items.append({"type": "eraser", "name": "ERASER"})
    items.append({"type": "clear", "name": "CLEAR"})

    count = len(items)
    slot_width = frame_width // count

    palette = []
    for i, item in enumerate(items):
        x1 = i * slot_width + PALETTE_MARGIN
        x2 = (i + 1) * slot_width - PALETTE_MARGIN
        y1 = PALETTE_MARGIN
        y2 = PALETTE_HEIGHT - PALETTE_MARGIN
        item["rect"] = (x1, y1, x2, y2)
        palette.append(item)
    return palette


def draw_palette(frame, palette, board, hovered_name=None):
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (frame.shape[1], PALETTE_HEIGHT), (20, 20, 20), -1)
    frame = cv2.addWeighted(overlay, 0.75, frame, 0.25, 0)

    for item in palette:
        x1, y1, x2, y2 = item["rect"]
        is_hovered = hovered_name == item["name"]

        if item["type"] == "color":
            swatch_color = config.COLORS[item["name"]]
            cv2.rectangle(frame, (x1, y1), (x2, y2), swatch_color, -1)
            is_selected = (not board.eraser_mode) and board.current_color_name == item["name"]
        elif item["type"] == "eraser":
            cv2.rectangle(frame, (x1, y1), (x2, y2), (90, 90, 90), -1)
            cv2.putText(frame, "ERASE", (x1 + 6, (y1 + y2) // 2 + 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
            is_selected = board.eraser_mode
        else:  # clear
            cv2.rectangle(frame, (x1, y1), (x2, y2), (50, 50, 50), -1)
            cv2.putText(frame, "CLEAR", (x1 + 6, (y1 + y2) // 2 + 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
            is_selected = False

        border_color = config.UI_ACCENT_COLOR if (is_hovered or is_selected) else (80, 80, 80)
        border_thickness = 3 if (is_hovered or is_selected) else 1
        cv2.rectangle(frame, (x1, y1), (x2, y2), border_color, border_thickness)

    return frame


def get_hovered_item(point, palette):
    if point is None:
        return None
    x, y = point
    for item in palette:
        x1, y1, x2, y2 = item["rect"]
        if x1 <= x <= x2 and y1 <= y <= y2:
            return item
    return None


def apply_selection(item, board):
    if item is None:
        return
    if item["type"] == "color":
        board.set_color(item["name"])
    elif item["type"] == "eraser":
        board.enable_eraser()
    elif item["type"] == "clear":
        board.clear()


# ==========================================================================
# Side panel (dark, modern status/instructions UI)
# ==========================================================================
def build_side_panel(height, board, mode, hand_present, camera_ok, save_message, save_message_time):
    panel = np.full((height, config.UI_PANEL_WIDTH, 3), config.UI_PANEL_COLOR, dtype=np.uint8)
    cv2.rectangle(panel, (0, 0), (config.UI_PANEL_WIDTH - 1, height - 1),
                  config.UI_PANEL_BORDER_COLOR, 2)

    font = cv2.FONT_HERSHEY_SIMPLEX
    x_pad = 16
    y = 34

    def line(text, scale=config.FONT_SCALE_NORMAL, color=config.UI_TEXT_PRIMARY,
              thickness=1, gap=26):
        nonlocal y
        cv2.putText(panel, text, (x_pad, y), font, scale, color, thickness, cv2.LINE_AA)
        y += gap

    # Title
    line("AI VIRTUAL", config.FONT_SCALE_TITLE, config.UI_TEXT_PRIMARY, 2, 28)
    line("DRAWING BOARD", config.FONT_SCALE_TITLE, config.UI_ACCENT_COLOR, 2, 40)
    cv2.line(panel, (x_pad, y - 12), (config.UI_PANEL_WIDTH - x_pad, y - 12),
              config.UI_PANEL_BORDER_COLOR, 1)
    y += 10

    # Drawing status
    if mode == "draw":
        line("DRAWING MODE: ACTIVE", config.FONT_SCALE_NORMAL, config.UI_SUCCESS_COLOR)
    elif mode == "select":
        line("MODE: SELECT / HOVER", config.FONT_SCALE_NORMAL, config.UI_WARNING_COLOR)
    else:
        line("MODE: IDLE", config.FONT_SCALE_NORMAL, config.UI_TEXT_SECONDARY)

    tool_label = "ERASER" if board.eraser_mode else board.current_color_name
    line(f"BRUSH: {tool_label}")
    line(f"SIZE: {board.current_thickness} PX")
    y += 6

    # Gesture instructions
    line("GESTURES:", config.FONT_SCALE_NORMAL, config.UI_ACCENT_COLOR)
    line("Index Finger      -> Draw", config.FONT_SCALE_SMALL, config.UI_TEXT_SECONDARY, 1, 22)
    line("Index + Middle    -> Select", config.FONT_SCALE_SMALL, config.UI_TEXT_SECONDARY, 1, 22)
    line("Pinch (over tool) -> Choose", config.FONT_SCALE_SMALL, config.UI_TEXT_SECONDARY, 1, 22)
    line("Closed Hand       -> Stop", config.FONT_SCALE_SMALL, config.UI_TEXT_SECONDARY, 1, 22)
    y += 10

    # Hand presence
    if not hand_present:
        line(config.MSG_NO_HAND, config.FONT_SCALE_SMALL, config.UI_WARNING_COLOR, 1, 20)
        y += 6

    # Camera status
    cam_text = "CAMERA: ONLINE" if camera_ok else "CAMERA: OFFLINE"
    cam_color = config.UI_SUCCESS_COLOR if camera_ok else config.UI_ERROR_COLOR
    line(cam_text, config.FONT_SCALE_NORMAL, cam_color)
    y += 10

    # Key instructions
    line("CONTROLS:", config.FONT_SCALE_NORMAL, config.UI_ACCENT_COLOR)
    line("Press C -> Clear", config.FONT_SCALE_SMALL, config.UI_TEXT_SECONDARY, 1, 20)
    line("Press S -> Save", config.FONT_SCALE_SMALL, config.UI_TEXT_SECONDARY, 1, 20)
    line("Press U -> Undo", config.FONT_SCALE_SMALL, config.UI_TEXT_SECONDARY, 1, 20)
    line("Press E -> Eraser", config.FONT_SCALE_SMALL, config.UI_TEXT_SECONDARY, 1, 20)
    line("Press +/- -> Brush Size", config.FONT_SCALE_SMALL, config.UI_TEXT_SECONDARY, 1, 20)
    line("Press Q -> Quit", config.FONT_SCALE_SMALL, config.UI_TEXT_SECONDARY, 1, 20)

    # Save confirmation (shown for a few seconds after saving)
    if save_message and (time.time() - save_message_time) < 2.5:
        cv2.putText(panel, save_message, (x_pad, height - 50), font,
                    config.FONT_SCALE_SMALL, config.UI_SUCCESS_COLOR, 1, cv2.LINE_AA)

    # Author footer
    cv2.line(panel, (x_pad, height - 34), (config.UI_PANEL_WIDTH - x_pad, height - 34),
              config.UI_PANEL_BORDER_COLOR, 1)
    cv2.putText(panel, f"By {config.AUTHOR_NAME}", (x_pad, height - 14), font,
                0.42, config.UI_TEXT_SECONDARY, 1, cv2.LINE_AA)

    return panel


def build_camera_error_frame():
    frame = np.full((config.FRAME_HEIGHT, config.FRAME_WIDTH + config.UI_PANEL_WIDTH, 3),
                     (20, 20, 20), dtype=np.uint8)
    text = config.MSG_CAMERA_FAIL
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.7
    thickness = 2
    (tw, th), _ = cv2.getTextSize(text, font, scale, thickness)
    x = max(20, (frame.shape[1] - tw) // 2)
    y = frame.shape[0] // 2
    cv2.putText(frame, "AI VIRTUAL DRAWING BOARD", (x, y - 60), font, 0.8,
                config.UI_ACCENT_COLOR, 2, cv2.LINE_AA)
    cv2.putText(frame, text, (x, y), font, scale, config.UI_ERROR_COLOR, thickness, cv2.LINE_AA)
    cv2.putText(frame, "Press Q to quit", (x, y + 60), font, 0.6,
                config.UI_TEXT_SECONDARY, 1, cv2.LINE_AA)
    return frame


# ==========================================================================
# Main application loop
# ==========================================================================
def main():
    cap = cv2.VideoCapture(config.CAMERA_INDEX)
    if cap.isOpened():
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)

    camera_ok = cap.isOpened()

    window_name = config.APP_TITLE
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)

    if not camera_ok:
        # Show a clear error UI instead of crashing, and allow the user
        # to quit gracefully.
        while True:
            cv2.imshow(window_name, build_camera_error_frame())
            key = cv2.waitKey(30) & 0xFF
            if key == ord(config.KEY_QUIT):
                break
        cap.release()
        cv2.destroyAllWindows()
        return

    detector = HandDetector()
    gesture = GestureController()
    board = DrawingBoard(config.FRAME_WIDTH, config.FRAME_HEIGHT)
    palette = build_palette(config.FRAME_WIDTH)

    last_draw_point = None
    prev_mode = "idle"
    save_message = ""
    save_message_time = 0.0

    try:
        while True:
            success, frame = cap.read()
            if not success or frame is None:
                # Camera was disconnected mid-session.
                camera_ok = False
                cv2.imshow(window_name, build_camera_error_frame())
                key = cv2.waitKey(30) & 0xFF
                if key == ord(config.KEY_QUIT):
                    break
                # Try to recover the camera on subsequent frames.
                continue

            camera_ok = True

            if config.FLIP_CAMERA:
                frame = cv2.flip(frame, 1)
            frame = cv2.resize(frame, (config.FRAME_WIDTH, config.FRAME_HEIGHT))

            frame = detector.find_hands(frame, draw=True)
            hand_present = detector.hand_detected()
            landmarks = detector.get_landmark_positions(frame) if hand_present else []

            fingers = detector.fingers_up(landmarks) if hand_present else None
            mode = gesture.update_mode(fingers)

            index_tip = detector.get_finger_tip(landmarks, "index") if hand_present else None

            hovered_item = None
            hovered_name = None

            if mode == "select":
                smoothed_point = gesture.smooth_point(index_tip)
                hovered_item = get_hovered_item(smoothed_point, palette)
                hovered_name = hovered_item["name"] if hovered_item else None

                is_pinching = gesture.is_pinching(landmarks, detector)
                if gesture.pinch_just_started(is_pinching) and hovered_item:
                    apply_selection(hovered_item, board)

                last_draw_point = None
                board.end_stroke()

            elif mode == "draw":
                gesture.pinch_just_started(False)  # keep pinch edge-state reset
                smoothed_point = gesture.smooth_point(index_tip)

                if prev_mode != "draw":
                    board.begin_stroke()
                    last_draw_point = smoothed_point

                if (last_draw_point is not None and smoothed_point is not None
                        and gesture.moved_enough(last_draw_point, smoothed_point)):
                    board.draw_line(last_draw_point, smoothed_point)
                    last_draw_point = smoothed_point

            else:  # idle
                gesture.pinch_just_started(False)
                gesture.smooth_point(None)
                gesture.reset_stroke()
                last_draw_point = None
                board.end_stroke()

            prev_mode = mode

            # Composite canvas over the camera feed.
            display_frame = board.overlay_on_frame(frame)
            display_frame = draw_palette(display_frame, palette, board, hovered_name)

            if not hand_present:
                cv2.putText(display_frame, config.MSG_NO_HAND,
                            (20, config.FRAME_HEIGHT - 30), cv2.FONT_HERSHEY_SIMPLEX,
                            0.7, config.UI_WARNING_COLOR, 2, cv2.LINE_AA)

            side_panel = build_side_panel(
                config.FRAME_HEIGHT, board, mode, hand_present, camera_ok,
                save_message, save_message_time,
            )

            combined = np.hstack((display_frame, side_panel))
            cv2.imshow(window_name, combined)

            key = cv2.waitKey(1) & 0xFF
            if key == ord(config.KEY_QUIT):
                break
            elif key == ord(config.KEY_CLEAR):
                board.clear()
            elif key == ord(config.KEY_SAVE):
                path = board.save(camera_frame=frame)
                save_message = f"Saved: {os.path.basename(path)}"
                save_message_time = time.time()
            elif key == ord(config.KEY_UNDO):
                board.undo()
            elif key == ord(config.KEY_ERASER_TOGGLE):
                board.toggle_eraser()
            elif key in (ord("+"), ord("=")):
                board.increase_thickness()
            elif key in (ord("-"), ord("_")):
                board.decrease_thickness()

    finally:
        detector.close()
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
