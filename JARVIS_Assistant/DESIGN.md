# J.A.R.V.I.S. – Technical Design Document

## 1. Architecture

```
main.py
  └─ JarvisApp (QApplication subclass)
       ├─ DatabaseManager          (database.py)
       ├─ ConfigManager            (config.py)
       ├─ TaskManager              (task_manager.py)
       ├─ ReminderManager          (reminder_manager.py)   ← QTimer-based
       ├─ NotificationManager      (notification_manager.py)
       ├─ SpeechEngine             (speech_engine.py)      ← pyttsx3 in QThread
       ├─ VoiceAssistant           (voice_assistant.py)    ← SpeechRecognition in QThread
       └─ UI Layer
            ├─ FloatingOrb         (ui/floating_orb.py)   ← always-on-top frameless
            ├─ TaskPanel           (ui/task_panel.py)      ← slides out from orb
            ├─ Dashboard           (ui/dashboard.py)       ← full window
            └─ SettingsDialog      (ui/settings.py)
```

## 2. UI Layer Details

### 2.1 FloatingOrb  (ui/floating_orb.py)
- Inherits QWidget.
- Flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool.
- setAttribute(WA_TranslucentBackground, True).
- Shape: circular mask applied via setMask().
- Size: 120 × 120 px (idle), animates to 0 when hidden.
- Painting: QPainter draws concentric glowing rings using QRadialGradient + QConicalGradient,
  arc-reactor hex pattern overlay.
- Pulse: QPropertyAnimation on a custom `glow_radius` Q_PROPERTY cycling 0.6 s ease-in-out loop.
- Drag: mousePressEvent / mouseMoveEvent store offset; moveEvent clamps to screen bounds.
- Click: single-click toggles TaskPanel; double-click opens Dashboard.

### 2.2 TaskPanel  (ui/task_panel.py)
- Inherits QWidget.
- Same flags as orb + WA_TranslucentBackground.
- Width: 360 px.  Height: auto (QScrollArea inner widget).
- Slide-in animation: QPropertyAnimation on geometry (x position) over 300 ms.
- Background: semi-transparent dark panel painted with QPainter (rounded rect, cyan border).
- Task items: custom QWidget rows with colored priority dot, checkbox, name label, deadline label.
- Progress ring: custom paintEvent drawing an arc (QPainter.drawArc) proportional to completion %.

### 2.3 Dashboard  (ui/dashboard.py)
- Inherits QWidget.
- Same translucency flags.
- Layout: QTabWidget-style side-nav using QPushButton sidebar + QStackedWidget content area.
- Tabs: Today, Weekly, History, Statistics, Reminders, Settings, Voice.
- Weekly chart: custom QPainter bar chart (no external chart library required).

### 2.4 Animations  (ui/animations.py)
- OrbPulseAnimation   – QPropertyAnimation on orb `opacity` property.
- PanelSlideAnimation – QPropertyAnimation on panel geometry.
- FadeAnimation       – QPropertyAnimation on window opacity.
- Helper: create_glow_effect() returns QGraphicsDropShadowEffect configured for cyan glow.

### 2.5 Styles  (ui/styles.py)
- Single module returning QSS stylesheet strings.
- Colour palette constants: CYAN (#00FFFF), ELECTRIC_BLUE (#0080FF), DARK_BG (#0A0A1A),
  PANEL_BG rgba(10, 10, 30, 200), BORDER_GLOW (#00BFFF).
- Fonts: Consolas / Segoe UI for monospace feel.

## 3. Data Layer

### 3.1 DatabaseManager  (database.py)
SQLite file: data/tasks.db

Tables:
```sql
tasks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  description TEXT,
  date_created TEXT,
  deadline TEXT,
  priority INTEGER DEFAULT 3,
  status TEXT DEFAULT 'pending',   -- pending | in_progress | completed
  category TEXT DEFAULT 'general',
  date_completed TEXT
)

daily_reports (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  report_date TEXT UNIQUE,
  total_tasks INTEGER,
  completed_tasks INTEGER,
  pending_tasks INTEGER,
  completion_percentage REAL,
  carried_forward INTEGER
)

user_settings (
  key TEXT PRIMARY KEY,
  value TEXT
)
```

### 3.2 ConfigManager  (config.py)
- Reads/writes user_settings via DatabaseManager.
- Provides typed getters/setters with defaults.
- Default settings map defined as class-level dict.

### 3.3 TaskManager  (task_manager.py)
- CRUD wrapper over DatabaseManager.
- Emits Qt signals: task_added, task_updated, task_deleted, task_completed.
- Provides: get_today_tasks(), get_weekly_stats(), get_pending_count(), move_to_tomorrow().

## 4. Voice Layer

### 4.1 SpeechEngine  (speech_engine.py)
- Wraps pyttsx3 in a QThread.
- Exposes speak(text) slot; enqueues utterances to avoid blocking UI.
- Configurable rate and voice from settings.

### 4.2 VoiceAssistant  (voice_assistant.py)
- Runs SpeechRecognition in a QThread with continuous listening loop.
- Wake-word detection → emits wake_word_detected signal.
- Command recognition → emits command_received(str) signal.
- Uses Vosk offline model when available (vosk-model-small-en-us).
- Falls back to recognize_google() when Vosk unavailable.
- Microphone enable/disable: stops/starts the thread.

## 5. Reminder & Notification Layer

### 5.1 ReminderManager  (reminder_manager.py)
- Uses a single QTimer (1-minute resolution) to check current time.
- Fires morning_trigger and evening_trigger signals at configured times.
- Checks task deadlines every minute; fires deadline_approaching(task_id) 15 min before deadline.

### 5.2 NotificationManager  (notification_manager.py)
- Uses winotify (Windows toast notifications library) for native notifications.
- Falls back to QSystemTrayIcon.showMessage() when winotify unavailable.

## 6. Windows Integration

### 6.1 Startup  (config.py helper)
- Registry path: HKCU\Software\Microsoft\Windows\CurrentVersion\Run
- Key name: "JarvisAssistant"
- Value: full path to pythonw.exe + main.py

### 6.2 System Tray  (main.py)
- QSystemTrayIcon with JARVIS icon.
- Context menu: Show / Hide Orb, Open Dashboard, Settings, Exit.

## 7. Threading Model
- Main thread: Qt event loop, all UI.
- SpeechWorker thread: pyttsx3 TTS (runs its own event loop via engine.runAndWait).
- VoiceListenerThread: continuous microphone read loop.
- DB operations: synchronous on main thread (SQLite is fast enough for single-user local use);
  wrapped in try/except to prevent crashes.

## 8. Error Handling Strategy
- All threads catch exceptions and emit error_occurred(str) signal to main thread.
- Main thread logs to data/jarvis.log and optionally shows tray notification.
- Missing optional dependencies (vosk, winotify) are caught at import time; features degrade gracefully.
