# GestureX — Touchless Hand-Gesture Computer Control System

**Control your computer without touching it — using hand gestures and computer vision.**

GestureX is a real-time hand gesture-based computer control system that enables touchless interaction with a computer. Built using Python, OpenCV and MediaPipe, it detects hand movements and translates them into computer actions.

The project brings together mouse control, media control, presentation navigation, brightness adjustment, two-hand zoom, virtual keyboard typing and gesture-controlled 3D perspective image rotation in a unified gesture control system. It also features a React-based dashboard for system interaction and a MySQL database for managing gesture mappings, settings and activity logs.

## ✨ Key Features

- **Unified Gesture Control:** Control mouse, media and presentations through a single gesture control system.
- **Mouse Control:** Move the cursor, perform left and right clicks, and scroll using hand gestures.
- **Two-Hand Zoom:** Zoom in and out using coordinated movements of both hands (Mode 2).
- **Media Control:** Adjust volume and control media playback through gestures.
- **Presentation Control:** Navigate slides using hand swipes when a supported presentation window is in the foreground.
- **Brightness Control:** Adjust screen brightness by moving an open palm closer to or farther from the camera.
- **Virtual Keyboard:** Type without a physical keyboard using index finger positioning and pinch gestures (Mode 3).
- **3D Perspective Image Rotation:** Rotate a real image in a 3D perspective plane using palm movements (Mode 4).
- **Directional Rotation:** Control image rotation through horizontal and vertical hand movements.
- **Automatic Image Loading:** Automatically load an image from a configured local folder.
- **Real-Time Hand Tracking:** Detect and track hand landmarks using MediaPipe.
- **Interactive Dashboard:** Monitor engine status, recognized gestures and activity history.
- **Database Integration:** Store gesture mappings, settings and system activity logs in MySQL.

## 🖐️ Unified Gesture Controls (Mode 1)

Unified Mode combines multiple computer interactions into a single gesture-based control system.

| Hand Gesture | Action |
|---|---|
| Open Hand | Move Cursor |
| Thumb + Index Finger Pinch | Left Click |
| Thumb + Middle Finger Pinch | Right Click |
| Index + Middle Fingers Together | Scroll |
| Index Finger Only | Volume Up |
| Index + Middle Fingers Apart (V Shape) | Volume Down |
| Closed Fist (held for 0.5 seconds) | Play / Pause |
| Open Hand Swipe Left | Next Slide |
| Open Hand Swipe Right | Previous Slide |

**Note:** Presentation swipe controls activate when a supported presentation window is in the foreground. Cursor movement is temporarily paused during slide navigation.

## 💡 Additional Gesture Controls (Mode 2)

Mode 2 introduces additional gesture-based computer interactions, including two-hand zoom and brightness adjustment.

### 🤲 Two-Hand Zoom Control

GestureX supports zoom control through coordinated movements of both hands.

| Hand Gesture | Action |
|---|---|
| Bring the Fingertips of Both Hands Together, Then Move Hands Apart | Zoom In |
| Move the Fingertips of Both Hands Closer Together | Zoom Out |

**How It Works:**

- Bring the fingertips of both hands together in front of the camera.
- Gradually move both hands away from each other to zoom in.
- Bring both hands closer together to zoom out.
- Zoom levels respond to changes in the distance between both hands.

### ☀️ Brightness Control

| Hand Gesture | Action |
|---|---|
| Open Palm Closer to Camera | Increase Brightness |
| Open Palm Farther from Camera | Decrease Brightness |
| Closed Fist | Play / Pause |

### Brightness Control Highlights

- Adjusts brightness based on the apparent size of the tracked palm.
- Maintains smooth brightness transitions without sudden jumps.
- Includes a minimum brightness limit of 5%.
- Uses background processing to keep camera interaction responsive.

**Note:** Brightness adjustment depends on compatible monitor hardware and DDC/CI support.

## ⌨️ Virtual Keyboard (Mode 3)

GestureX introduces a virtual QWERTY keyboard that allows users to type without touching a physical keyboard.

The keyboard appears directly in the camera window. Users can move their index finger through an active selection zone to navigate the keys and use a pinch gesture to press them.

### Keyboard Gesture Controls

| Hand Gesture | Action |
|---|---|
| Index Finger Movement | Move Keyboard Pointer |
| Thumb + Index Finger Pinch | Press Selected Key |

### Keyboard Features

- **QWERTY Layout:** Includes a number row, three letter rows and a bottom row of functional keys.
- **Key Highlighting:** The currently selected key is highlighted in yellow.
- **Touchless Typing:** Select and press keys using hand gestures.
- **Shift:** Enables uppercase input for the next character.
- **Caps Lock:** Toggles uppercase input until disabled.
- **Space:** Inserts a space between words.
- **Backspace:** Deletes the previous character.
- **Enter:** Executes the Enter key action in the focused application.

### How It Works

1. The index fingertip is tracked using MediaPipe hand landmarks.
2. An active selection zone maps finger movement to the virtual keyboard.
3. The key under the pointer is highlighted in yellow.
4. Pinching the thumb and index finger presses the selected key.
5. The selected character is typed into the currently focused application, such as Notepad or a browser.

### Interaction & Accuracy

- Smooth pointer movement reduces unwanted cursor movement.
- Pointer movement temporarily freezes during a pinch to prevent incorrect key selection.
- A 0.35-second cooldown prevents multiple inputs from a single pinch.
- Shift works for one character, while Caps Lock remains active until toggled again.
- Other gesture controls remain disabled while Mode 3 is active.

**Note:** Select the desired application and ensure its input field is focused before starting virtual typing.

## 🖼️ 3D Perspective Image Rotation (Mode 4)

GestureX introduces an interactive image rotation experience that transforms a regular 2D image into a perspective-based 3D rotating plane. Users can control its rotation through real-time palm movements in front of the camera.

Instead of displaying a wireframe model, Mode 4 renders an actual image as a 3D perspective plane. The image is automatically loaded from a configured local folder, allowing users to display their own pictures without modifying the application logic.

### Hand Movement Controls

| Hand Movement | Action |
|---|---|
| Move Palm Right | Right Rotation |
| Move Palm Left | Left Rotation |
| Move Palm Up | Upward Rotation |
| Move Palm Down | Downward Rotation |
| Keep Palm Still | Stop Rotation |

### How It Works

- Tracks palm movement using MediaPipe hand landmarks.
- Calculates displacement between consecutive frames.
- Uses hand movement direction and displacement to control image rotation.
- Selects the dominant movement axis to prevent simultaneous horizontal and vertical rotation.
- Stops rotation when the hand remains stationary.
- Resets the movement baseline when the hand is no longer detected.

### Visualization Highlights

- **Real Image Rendering:** Displays an actual image instead of a wireframe model.
- **3D Perspective Rotation:** Rotates the image plane around horizontal and vertical axes.
- **Perspective Transformation:** Uses OpenCV `getPerspectiveTransform()` to calculate the transformation matrix.
- **Image Warping:** Uses `warpPerspective()` to render the rotated image.
- **Automatic Image Loading:** Scans the configured folder and loads the first supported image alphabetically.
- **Image Optimization:** Resizes large images to improve rendering performance.
- **Dominant-Axis Control:** Activates one rotation axis at a time based on the direction of palm movement.
- **Touchless Interaction:** Controls image rotation using palm movements without a mouse or keyboard.

### Image Configuration

The default image directory is:

`C:\Users\arans\Pictures`

**Supported Image Formats:**

- JPG
- JPEG
- PNG
- BMP
- WEBP

To use a different folder, update the `IMAGE_DIR` variable in `backend/gesture/model4d.py`.

The application automatically scans the configured folder and selects the first supported image alphabetically.

If no supported image is found, the mode displays an error message.

### Activation

Press `4` in the camera window to activate Mode 4.

Move your palm in different directions to rotate the image. Keep your hand still to stop the rotation.

The feature currently supports rotation only; zoom functionality is not included.

## ⌨️ Camera Window Keyboard Shortcuts

| Key | Action |
|---|---|
| `1` | Switch to Unified Mode |
| `2` | Switch to Additional Features Mode |
| `3` | Switch to Virtual Keyboard Mode |
| `4` | Switch to 3D Perspective Image Rotation Mode |
| `q` | Exit Gesture Control |

## 🖥️ Dashboard Features

- Start and stop gesture control.
- Live engine connection and running status.
- Real-time recognized hand pose.
- Slideshow status indicator.
- Unified gesture mapping table.
- Event history with timestamps.
- Backend API integration.
- Live brightness percentage indicator.

## 🛠️ Technology Stack

### Backend

- Python
- FastAPI
- OpenCV
- MediaPipe
- NumPy
- PyAutoGUI
- MySQL
- Uvicorn

### Frontend

- React.js
- Vite
- JavaScript
- CSS

## 📂 Project Structure

```text
GestureX/
│
├── backend/
│   ├── gesture/
│   │   ├── actions.py
│   │   ├── camera.py
│   │   ├── engine.py
│   │   ├── keyboard.py
│   │   ├── model4d.py
│   │   ├── modes.py
│   │   ├── recognizer.py
│   │   ├── tracker.py
│   │   └── unified.py
│   │
│   ├── api.py
│   ├── database.py
│   ├── main.py
│   ├── mouse_unified.py
│   ├── hand_landmarker.task
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── App.css
│   │   ├── App.jsx
│   │   ├── api.js
│   │   └── main.jsx
│   │
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
│
├── .gitignore
└── README.md
```

## ⚙️ Installation & Setup

### Prerequisites

Make sure the following are installed on your system:

- Python
- Node.js and npm
- MySQL Server
- Webcam

### 1. Clone the Repository

```bash
git clone https://github.com/arifansarii/GestureX.git
cd GestureX
```

### 2. Set Up the Python Environment

Navigate to the backend directory:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install the required dependencies:

```bash
python -m pip install -r requirements.txt
```

### 3. Configure MySQL

Make sure MySQL Server is installed and running.

Create a `.env` file inside the `backend` directory:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
```

Replace `your_mysql_password` with your actual MySQL password.

The application automatically creates the `gesturex` database, required tables and default gesture mappings when the API starts.

### 4. Start the Backend API

From the `backend` directory, run:

```bash
uvicorn api:app --reload
```

The API will be available at:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 5. Start the Frontend Dashboard

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install the frontend dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Open the local Vite URL displayed in the terminal, usually:

```text
http://localhost:5173
```

## 🚀 Running GestureX

Follow these steps to run the complete application:

1. Start the MySQL Server.
2. Start the backend API.
3. Start the React dashboard.
4. Open the dashboard in your browser.
5. Click **Start** to activate gesture control.
6. Use the supported hand gestures to interact with your computer.
7. Click **Stop** to deactivate the gesture engine.

### Standalone Mode

GestureX can also run its camera engine independently, without the dashboard or API.

Navigate to the backend directory:

```bash
cd backend
```

Run:

```bash
python main.py
```

Press `q` in the camera window to exit.

## 📸 Screenshots & Demo

Screenshots and a demonstration video/GIF will be added here to showcase GestureX's dashboard, interface and real-time gesture control capabilities.

## 🔮 Future Improvements

- Enhanced gesture history and activity tracking.
- User-configurable gesture sensitivity.
- Improved gesture recognition and responsiveness.
- Additional gesture-based computer interactions.

## 👨‍💻 Author

**Arif Ansari**

Computer Science & Engineering (AI & ML)

- **GitHub:** [@arifansarii](https://github.com/arifansarii)
- **Project Repository:** [GestureX](https://github.com/arifansarii/GestureX)

---

**GestureX — Interact Naturally. Control Seamlessly.**