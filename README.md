# GestureX — Touchless Hand-Gesture Computer Control System

**Control your computer without touching it — using hand gestures and computer vision.**

GestureX is a real-time hand gesture-based computer control system that enables touchless interaction with a computer. Built using Python, OpenCV and MediaPipe, it detects hand movements and translates gestures into computer actions.

The project combines mouse control, media control, presentation navigation, brightness adjustment and two-hand zoom into a unified gesture control system, supported by a React-based dashboard and a MySQL database.

## ✨ Key Features

- **Unified Gesture Control:** Control mouse, media and presentations without switching between modes.
- **Mouse Control:** Move the cursor, perform left and right clicks, and scroll using hand gestures.
- **Two-Hand Zoom:** Perform zoom interactions using coordinated two-hand gestures.
- **Media Control:** Adjust volume and control playback through gestures.
- **Presentation Control:** Navigate slides using hand swipes when a presentation window is in the foreground.
- **Brightness Control:** Adjust screen brightness by moving an open palm closer to or farther from the camera.
- **Mode-Based Interaction:** Switch between unified controls and additional gesture-based features.
- **Real-Time Hand Tracking:** Detect and track hand landmarks using MediaPipe.
- **Interactive Dashboard:** Monitor engine status, recognized gestures and event history.
- **Database Integration:** Store gesture mappings, settings and system activity logs in MySQL.

## 🖐️ Unified Gesture Controls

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
| Coordinated Two-Hand Gesture | Zoom Control |

**Note:** Presentation swipe controls activate when a supported presentation window is in the foreground. Cursor movement is temporarily paused during slide navigation.

## 💡 Additional Gesture Controls (Mode 2)

Mode 2 introduces additional gesture-based computer interactions.

| Hand Gesture | Action |
|---|---|
| Open Palm Closer to Camera | Increase Brightness |
| Open Palm Farther from Camera | Decrease Brightness |
| Closed Fist | Play / Pause |

**Brightness Control Highlights:**

- Adjusts brightness according to the apparent size of the tracked palm.
- Maintains smooth brightness transitions without sudden jumps.
- Includes a minimum brightness limit of 5%.
- Uses background processing to keep camera interaction responsive.

**Note:** Brightness adjustment depends on compatible monitor hardware and DDC/CI support.

## ⌨️ Camera Window Keyboard Shortcuts

| Key | Action |
|---|---|
| `1` | Switch to Unified Mode |
| `2` | Switch to Additional Features Mode |
| `q` | Exit Gesture Control |

## 🖥️ Dashboard Features

- Start and Stop gesture control.
- Live engine connection and running status.
- Real-time recognized hand pose.
- Slideshow status indicator.
- Unified gesture mapping table.
- Event history with timestamps.
- Backend API integration.
- Live brightness percentage indicator.

## 🛠️ Technology Stack

**Backend**
- Python
- FastAPI
- OpenCV
- MediaPipe
- PyAutoGUI
- MySQL
- Uvicorn

**Frontend**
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

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

### 3. Configure MySQL

Make sure the MySQL Server is installed and running.

Create a `.env` file inside the `backend` directory:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
```

Replace `your_mysql_password` with your MySQL password.

The application automatically creates the `gesturex` database, required tables and default gesture mappings when the API starts.

### 4. Start the Backend API

From the `backend` directory:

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

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local Vite URL displayed in the terminal, usually:

```text
http://localhost:5173
```

## 🚀 Running GestureX

1. Start the MySQL Server.
2. Start the backend API.
3. Start the React dashboard.
4. Open the dashboard in your browser.
5. Click **Start** to activate gesture control.
6. Use the supported hand gestures to interact with your computer.
7. Click **Stop** to deactivate the engine.

### Standalone Mode

GestureX can also run its camera engine without the dashboard or API:

```bash
cd backend
python main.py
```

Press `q` in the camera window to exit.

## 📸 Screenshots & Demo

Screenshots and a demonstration video/GIF will be added here.

## 🔮 Future Improvements

- Virtual keyboard for touchless typing.
- Gesture history enhancements.
- User-configurable gesture sensitivity.
- Improved gesture recognition and responsiveness.
- Additional gesture-based computer interactions.

## 👨‍💻 Author

**Arif Ansari**

Computer Science & Engineering (AI & ML)

- GitHub: [@arifansarii](https://github.com/arifansarii)
- Project Repository: [GestureX](https://github.com/arifansarii/GestureX)

---

**GestureX — Interact Naturally. Control Seamlessly.**
