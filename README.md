# GestureX — Touchless Hand-Gesture Computer Control System

**Control your computer without touching it — using hand gestures and computer vision.**

GestureX is a real-time hand gesture-based computer control system that enables touchless interaction with a computer. Built using Python, OpenCV and MediaPipe, it detects hand movements and translates them into computer actions.

The project brings together mouse control, media control, presentation navigation, brightness adjustment, two-hand zoom, virtual keyboard typing and gesture-controlled 3D image and model interaction in a unified gesture control system. It also features a React-based dashboard for system interaction and a MySQL database for managing gesture mappings, settings and activity logs.

## ✨ Key Features

- **Unified Gesture Control:** Control mouse, media and presentations through a single gesture control system.
- **Mouse Control:** Move the cursor, perform left and right clicks, and scroll using hand gestures.
- **Two-Hand Zoom:** Zoom in and out using coordinated movements of both hands (Mode 2).
- **Media Control:** Adjust volume and control media playback through gestures.
- **Presentation Control:** Navigate slides using hand swipes when a supported presentation window is in the foreground.
- **Brightness Control:** Adjust screen brightness by moving an open palm closer to or farther from the camera.
- **Virtual Keyboard:** Type without a physical keyboard using index finger positioning and pinch gestures (Mode 3).
- **3D Image & Model Viewer:** Display and interact with 3D perspective images and actual `.obj` wireframe models (Mode 4).
- **Multi-Item Gallery:** Load and navigate between multiple images and 3D models from a single configured folder.
- **Gesture-Based Gallery Navigation:** Switch between gallery items using index-finger pointing and directional hand swipes.
- **3D Object Rotation:** Rotate the active image or 3D model using palm movements.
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

## 🖼️ 3D Model Viewer & Gesture-Controlled Gallery (Mode 4)

GestureX introduces an interactive 3D visualization experience that supports both regular images and actual 3D models.

Mode 4 transforms regular 2D images into 3D perspective-based rotating planes and renders `.obj` files as actual 3D wireframe models.

Unlike the earlier single-image implementation, the enhanced gallery system automatically scans a configured local folder and loads multiple supported images and 3D models into a unified gallery.

Users can navigate between gallery items using index-finger pointing and directional swipes, while palm movements control the rotation of the currently active item.

### Supported Content

| File Type | Rendering |
|---|---|
| JPG | 3D Perspective Image |
| JPEG | 3D Perspective Image |
| PNG | 3D Perspective Image |
| BMP | 3D Perspective Image |
| WEBP | 3D Perspective Image |
| OBJ | 3D Wireframe Model |

### 🖐️ Gesture Controls

**Gallery Navigation — ONE Pose**

Raise your index finger to activate the pointing gesture and swipe horizontally to navigate between gallery items.

| Hand Movement | Action |
|---|---|
| ONE Pose + Swipe Left | Next Gallery Item |
| ONE Pose + Swipe Right | Previous Gallery Item |

**3D Rotation — PALM Pose**

Show an open palm and move your hand in different directions to rotate the currently active image or 3D model.

| Hand Movement | Action |
|---|---|
| Move Palm Right | Right Rotation |
| Move Palm Left | Left Rotation |
| Move Palm Up | Upward Rotation |
| Move Palm Down | Downward Rotation |
| Keep Palm Still | Stop Rotation |

**Important:** Gallery navigation and object rotation use separate gestures. ONE is reserved for gallery switching, while PALM controls object rotation.

### 📂 Multi-Item Gallery System

- **Automatic Folder Scanning:** Scans the configured `MODEL_DIR` directory for supported images and `.obj` files.
- **Mixed Gallery:** Loads images and 3D models into a single gallery.
- **Automatic Item Loading:** Creates a collection of available gallery items without requiring manual file selection.
- **Dynamic Rendering:** Automatically selects the appropriate rendering method based on the active item's file type.
- **Gallery Navigation:** Move between available items using ONE-pose directional swipes.
- **Active Item Indicator:** Displays the current gallery position and filename in the camera window using the format `[current_index/total] filename`.

### 🧊 OBJ 3D Model Rendering

GestureX supports actual 3D geometry through `.obj` model files.

- **OBJ Parsing:** Reads vertex (`v`) and face (`f`) data from OBJ files.
- **Vertex Processing:** Centers and normalizes model vertices to maintain a consistent unit-size representation.
- **Wireframe Generation:** Extracts edges from model faces to generate the wireframe structure.
- **3D Rendering:** Displays actual 3D mesh geometry instead of treating the model as a flat image.
- **Gesture Interaction:** Rotate the active 3D model through palm movements.

### ⚙️ Technical Highlights

- Uses MediaPipe hand landmarks for real-time gesture detection.
- Implements a `POINT_MEMORY` grace period of 0.4 seconds to maintain pointing recognition during temporary pose-detection flickering.
- Improves swipe reliability during fast hand movements.
- Separates gallery navigation and rotation gestures to prevent interaction conflicts.
- Uses separate rendering functions for images and 3D models.
- Maintains gallery position and active filename through an on-screen indicator.

### Image & Model Configuration

Place supported images and `.obj` model files inside the configured `MODEL_DIR` folder.

To change the folder location, update the `MODEL_DIR` variable in:

`backend/gesture/model4d.py`

The application automatically scans the folder and loads the available supported files into the gallery.

**Example folder contents:**

```text
MODEL_DIR/
│
├── image1.jpg
├── image2.png
├── image3.webp
├── model1.obj
├── model2.obj
└── model3.obj
```

### Activation

Press `4` in the camera window to activate Mode 4.

- Raise your index finger and swipe left or right to switch gallery items.
- Show an open palm and move your hand to rotate the active image or 3D model.
- Check the bottom of the camera window to see the currently active filename and gallery position.

## ⌨️ Camera Window Keyboard Shortcuts

| Key | Action |
|---|---|
| `1` | Switch to Unified Mode |
| `2` | Switch to Additional Features Mode |
| `3` | Switch to Virtual Keyboard Mode |
| `4` | Switch to 3D Model Viewer & Gallery Mode |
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