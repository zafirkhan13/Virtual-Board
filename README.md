# AI Virtual Drawing Board Using Hand Gestures

A real-time, touchless drawing application for Windows built with **Python, OpenCV, and MediaPipe**. It uses a standard webcam to track your hand and lets you draw in the air with your index finger — no mouse, stylus, or touchscreen required.

---

## 1. Project Overview

This project is a college-level Artificial Intelligence / Computer Vision demonstration. It combines real-time hand landmark detection (MediaPipe Hands) with a custom gesture-recognition layer and a virtual canvas to create a "draw in the air" experience, rendered inside a modern, dark-themed desktop UI.

## 2. Problem Statement

Traditional digital drawing requires physical input devices (mouse, stylus, touchscreen). This limits accessibility in touchless or hygiene-sensitive contexts (e.g. presentations, kiosks, classrooms) and doesn't showcase how computer vision can replace physical interaction. There is a need for a lightweight, local, no-hardware-beyond-a-webcam solution that lets a user draw purely through hand gestures.

## 3. Objective

Build a modular, well-documented, locally-running application that:
- Detects a hand and its 21 landmarks in real time from webcam video.
- Interprets specific finger configurations as drawing/selection/idle gestures.
- Translates the tracked index-fingertip position into smooth strokes on a virtual canvas.
- Provides brush color/thickness control, an eraser, undo, clear, and save — all through gestures and/or keyboard — inside a polished, professional UI suitable for a live demo.

## 4. Features

- Real-time webcam capture with error handling for missing/disconnected cameras
- MediaPipe-based hand detection and 21-point landmark tracking
- Index-finger tip tracking with exponential coordinate smoothing (jitter reduction)
- Touchless air-drawing with smooth, connected strokes
- On-screen palette: 6 brush colors, eraser, and clear — selectable via a pinch gesture
- Adjustable brush thickness (keyboard `+` / `-`)
- Eraser mode (keyboard `E` or palette selection)
- Clear canvas (keyboard `C` or palette selection)
- Undo last stroke/action (keyboard `U`)
- Save the drawing as a timestamped PNG (keyboard `S`)
- Live drawing/camera/gesture status shown in a dark side panel
- "Show your hand to the camera" prompt when no hand is detected
- Clear, friendly message if the webcam cannot be accessed
- `Q` to quit at any time

## 5. How It Works

1. `main.py` opens the webcam and starts the frame loop.
2. Each frame is passed to `hand_detector.py`, which runs MediaPipe Hands and returns 21 pixel-space landmarks for the first detected hand (if any).
3. `hand_detector.py` also computes which fingers are extended ("up") using landmark geometry (tip vs. PIP-joint position).
4. `gesture_controller.py` turns that finger state into a stabilized mode (`draw`, `select`, or `idle`) using a short frame-hold filter (so momentary noise doesn't flicker the mode), and smooths the fingertip coordinates with exponential smoothing.
5. `drawing_board.py` receives consecutive smoothed points while in `draw` mode and draws connected line segments onto an in-memory canvas (a NumPy image), respecting the current color/thickness/eraser state.
6. The canvas is composited on top of the live camera frame and rendered next to a dark status panel built in `main.py`, then shown in an OpenCV window.

## 6. Gesture Controls

| Gesture | Action |
|---|---|
| ☝️ Index finger raised (only) | **Draw** — moves the fingertip draws on the canvas |
| ✌️ Index + middle finger raised | **Select mode** — move over the top palette without drawing |
| 🤏 Pinch (thumb + index touch) while in Select mode, over a swatch | **Choose** that color / eraser / clear |
| ✊ Closed hand / other fingers | **Idle** — drawing stops, nothing is marked |

Gesture thresholds (pinch distance, hold-frame count, smoothing factor) are all configurable in `config.py`, and the mode-hold filter is specifically designed to minimize accidental strokes from brief detection noise.

## 7. Drawing Mechanism

- The canvas is a persistent NumPy image the same size as the camera frame.
- While in `draw` mode, each new smoothed fingertip position is connected to the previous one with an anti-aliased line (`cv2.line`), forming a continuous stroke.
- A minimum-movement threshold discards near-duplicate points caused by tracking jitter.
- If hand tracking is briefly lost, the current stroke ends cleanly (no stray line to a "jumped" position) and a new stroke begins fresh once the hand reappears.
- Before each new stroke (and before Clear), a snapshot of the canvas is pushed onto an undo stack (capped at `MAX_UNDO_STEPS`) so `U` can step backward.
- `S` saves the canvas (or canvas + camera composite, depending on `config.py`) as a timestamped PNG in `saved_drawings/`.

## 8. Technologies

- **Python 3.9+**
- **OpenCV** (`opencv-python`) — video capture, drawing primitives, UI rendering
- **MediaPipe** — hand landmark detection (`mp.solutions.hands`)
- **NumPy** — canvas/image array operations

No paid APIs or cloud services are used. All processing runs locally on your machine.

## 9. Project Structure

```
Zafir-AI-Virtual-Drawing-Board/
├── main.py                # Application loop, window, palette, side-panel UI, keyboard controls
├── hand_detector.py        # MediaPipe Hands wrapper: detection, landmarks, finger-up logic
├── drawing_board.py         # Canvas, strokes, colors, eraser, undo, save
├── gesture_controller.py    # Gesture-to-mode logic, coordinate smoothing, pinch detection
├── config.py                 # All configurable settings (camera, thresholds, colors, UI, author)
├── requirements.txt
├── README.md
├── .gitignore
├── LICENSE
├── assets/                    # Reserved for icons/images used by the app (empty by default)
└── screenshots/                # Put demo screenshots here for your report/submission
```

Every file imported by another module in this project actually exists in the project — there are no placeholder or missing files.

## 10. Requirements

- Windows 10/11 (primary target), though the code is cross-platform pure Python/OpenCV/MediaPipe
- Python 3.9–3.11 recommended (check MediaPipe's supported versions for your platform)
- A working webcam
- Packages listed in `requirements.txt`

## 11. Installation

```bash
# 1. Extract the ZIP and open the folder in VS Code / a terminal
cd Zafir-AI-Virtual-Drawing-Board

# 2. (Recommended) create a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt
```

## 12. Running Instructions

```bash
python main.py
```

A window titled **"AI VIRTUAL DRAWING BOARD"** will open showing your webcam feed with hand landmarks, the drawing canvas, an on-screen color palette, and a dark status panel.

## 13. Usage

1. Show your hand to the camera (raise it into frame).
2. Raise **only your index finger** and move it to draw.
3. Raise **index + middle fingers** to enter Select mode, hover over the top palette, and **pinch** (touch thumb to index finger) to pick a color, the eraser, or Clear.
4. Use the keyboard at any time:
   - `C` — Clear canvas
   - `S` — Save drawing (PNG, timestamped, saved to `saved_drawings/`)
   - `U` — Undo last stroke
   - `E` — Toggle eraser
   - `+` / `-` — Increase / decrease brush thickness
   - `Q` — Quit

## 14. Troubleshooting

- **"Unable to access webcam..."** — Close other apps using the camera (Zoom, Teams, other browser tabs), check Windows camera privacy permissions (Settings → Privacy → Camera), and confirm `CAMERA_INDEX` in `config.py` matches your device (try `0`, `1`, `2`...).
- **Hand not detected reliably** — Ensure good, even lighting and keep your hand within the frame; you can lower `MIN_DETECTION_CONFIDENCE` / `MIN_TRACKING_CONFIDENCE` slightly in `config.py`.
- **Drawing feels jittery** — Increase `SMOOTHING_FACTOR` (closer to 1.0) in `config.py`. Note this adds slight lag in exchange for smoother lines.
- **Pinch selection not registering** — Try a slightly larger `PINCH_THRESHOLD` in `config.py`, or make sure your fingertip is clearly within a palette swatch before pinching.
- **MediaPipe install issues** — Confirm your Python version is supported by the `mediapipe` version in `requirements.txt`; consult MediaPipe's official documentation for your specific Python/OS combination.

## 15. Windows Compatibility

This project targets Windows 10/11 and was written and structured for that environment (paths, dependencies, and instructions assume Windows + VS Code). It uses only cross-platform libraries (OpenCV, MediaPipe, NumPy), so it should also run on macOS/Linux with the same installation steps, but Windows is the primary, intended platform for this submission. Physical webcam testing on real Windows hardware was **not** performed as part of producing this project package — please test on your target machine and adjust `config.py` (especially `CAMERA_INDEX` and confidence thresholds) as needed.

## 16. Privacy

All webcam frames are processed **entirely on your local machine** using OpenCV and MediaPipe. No video, images, or hand-tracking data are recorded, stored, transmitted, or uploaded anywhere — there are no network calls, cloud services, or paid APIs in this project. The **only** time an image is written to disk is when you explicitly press `S` to save your drawing, which is stored locally in the `saved_drawings/` folder.

## 17. Author Information

- **Name:** Zafir Khan
- **Email:** 2008zafirkhan@gmail.com
- **LinkedIn:** https://www.linkedin.com/in/zafir-khan-0b2098423/

## 18. Configuration / Editing Guide

All tunable behavior lives in `config.py`, including:

- `CAMERA_INDEX`, `FRAME_WIDTH`, `FRAME_HEIGHT`, `FLIP_CAMERA` — camera setup
- `MIN_DETECTION_CONFIDENCE`, `MIN_TRACKING_CONFIDENCE`, `MODEL_COMPLEXITY` — MediaPipe detection sensitivity
- `PINCH_THRESHOLD`, `GESTURE_HOLD_FRAMES`, `FINGER_UP_RATIO` — gesture thresholds
- `SMOOTHING_FACTOR`, `MIN_MOVEMENT_THRESHOLD` — coordinate smoothing / jitter control
- `DEFAULT_BRUSH_THICKNESS`, `MIN_BRUSH_THICKNESS`, `MAX_BRUSH_THICKNESS`, `BRUSH_THICKNESS_STEP`, `ERASER_THICKNESS` — brush sizing
- `COLORS`, `DEFAULT_COLOR_NAME` — available brush colors (BGR tuples)
- `CANVAS_BACKGROUND_COLOR`, `CANVAS_BLEND_WITH_CAMERA`, `MAX_UNDO_STEPS` — canvas behavior
- `SAVE_DIRECTORY`, `SAVE_FILENAME_PREFIX`, `SAVE_FILE_EXTENSION`, `SAVE_ONLY_CANVAS` — save behavior
- `UI_PANEL_COLOR`, `UI_ACCENT_COLOR`, `UI_TEXT_PRIMARY`, `UI_PANEL_WIDTH`, etc. — UI theme
- `AUTHOR_NAME`, `AUTHOR_EMAIL`, `AUTHOR_LINKEDIN` — author info shown in the UI/README

Change any value in `config.py` and re-run `main.py` — no other file needs to be edited for basic customization.

---

### Disclaimer

This project is provided as a functional academic/demonstration prototype. It has been checked for internal code consistency (imports, module references, function signatures, and logic flow), but it is **not** claimed to be 100% accurate, production-ready, or validated against physical webcam hardware. Real-world performance will vary with lighting, camera quality, and hand positioning — please test and tune `config.py` for your setup.

---

*Licensed under the MIT License — see `LICENSE` for details.*
