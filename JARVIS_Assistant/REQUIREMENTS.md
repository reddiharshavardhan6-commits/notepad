# J.A.R.V.I.S. – Requirements Specification

## 1. Overview
A personal daily task management assistant with a futuristic transparent holographic interface,
running natively on Windows as a desktop application built with Python 3 and PySide6.

**Core priorities (in order): Privacy → Data safety → Low resource use → Reliability → Visual quality.**

---

## 2. Functional Requirements

### 2.1 Floating Orb (Mode 1 – Idle)
- FR-01  A small circular orb (120 px diameter) appears on first launch and on every Windows startup.
- FR-02  The orb has a transparent background; the desktop is visible through it.
- FR-03  The orb displays cyan/electric-blue glowing rings and a "J.A.R.V.I.S." arc-reactor style logo.
- FR-04  The orb pulse animation runs only while the orb is visible and the system is not under load.
          Animation pauses automatically when the orb is obscured or the user is inactive.
- FR-05  The orb stays on top of all other windows.
- FR-06  The orb is draggable anywhere on screen.
- FR-07  The last orb position persists across application restarts.
- FR-08  A microphone status indicator dot is shown on the orb (green = listening, grey = disabled).
- FR-09  The orb does not intercept mouse clicks intended for windows behind it (click-through when idle).

### 2.2 Task Panel (Mode 2)
- FR-10  Single-clicking the orb expands a holographic side-panel (360 px wide, dynamic height).
- FR-11  The panel shows the user's name, greeting, current date and time (live clock).
- FR-12  The panel lists today's tasks with status icons (pending / in-progress / done).
- FR-13  A circular progress indicator shows today's completion percentage.
- FR-14  An "Add Task" quick-entry button is visible.
- FR-15  The panel collapses back to the orb when clicking the orb again or pressing Escape.
- FR-16  Panel height adjusts dynamically (min 420 px, max 80 % screen height) based on task count.

### 2.3 Full Dashboard (Mode 3)
- FR-17  A "Dashboard" button on the task panel opens the full dashboard window.
- FR-18  Dashboard sections: Today's Tasks, Weekly Productivity graph, Task History, Statistics,
         Reminders, Settings, Voice Assistant Controls.
- FR-19  Dashboard is a resizable frameless window (900 × 650 px default).

### 2.4 Task Management
- FR-20  Each task stores: id, name, description, date_created, deadline, priority (1–5), status, category.
- FR-21  Users can add, edit, delete, and complete tasks via UI.
- FR-22  Users can change task priority and deadline.
- FR-23  Completed tasks are visually distinguished (strikethrough + dimmed).
- FR-24  Tasks are persisted in SQLite and survive application restarts.

### 2.5 Morning Greeting
- FR-25  At configurable morning time (default 08:00), JARVIS expands the orb automatically.
- FR-26  JARVIS speaks: "Good morning! What are your plans for today?"
- FR-27  User can add tasks via typing or voice in the morning session.

### 2.6 Evening Review
- FR-28  At configurable evening time (default 20:00), JARVIS expands automatically.
- FR-29  JARVIS speaks: "Good evening! Have you completed today's tasks?"
- FR-30  Unfinished tasks are presented one-by-one with options: Completed / Not Completed / Move to Tomorrow.
- FR-31  A daily report is generated and stored: total, completed, pending, percentage, carried-forward.

### 2.7 Voice Assistant
- FR-32  A configurable wake word (default "hey jarvis") activates listening.
- FR-33  Supported voice commands: add task, show tasks, mark <task> completed, pending count,
         show productivity, open dashboard, minimize.
- FR-34  Voice output uses pyttsx3 (offline TTS).
- FR-35  Voice input uses SpeechRecognition; Vosk offline model preferred; Google fallback when unavailable.
- FR-36  **Voice recordings are never saved to disk under any circumstance.**
- FR-37  Microphone is DISABLED by default; user must explicitly enable it in Settings.
- FR-38  When disabled, the microphone listener thread does not start and no audio device is opened.
- FR-39  Microphone status indicator on orb reflects real-time state.

### 2.8 Notifications
- FR-40  Windows toast notifications fire for: task deadlines (15 min before), morning greeting, evening review.
- FR-41  Notification frequency is throttled: same task cannot trigger more than one deadline notification
         per hour.
- FR-42  Notifications can be fully disabled from Settings.
- FR-43  System tray icon allows show/hide and exit.

### 2.9 Settings
- FR-44  User can configure: assistant name, wake word, orb position, transparency (40–95 %),
         animation speed, voice on/off, morning time, evening time, start-with-Windows,
         notifications on/off, microphone on/off.
- FR-45  Settings persist in SQLite user_settings table.

### 2.10 Windows Integration
- FR-46  "Start with Windows" creates/removes a registry entry under
         HKCU\Software\Microsoft\Windows\CurrentVersion\Run.  Disabled by default.
- FR-47  Application minimises to system tray (not taskbar) when the orb's close/hide action is used.
- FR-48  "Exit" in the tray menu cleanly shuts down all threads and exits the process.
- FR-49  On startup, the application checks for an existing process (by PID lock file) and exits if
         one is already running, preventing duplicate background processes.

---

## 3. Privacy Requirements
- PR-01  All task data is stored locally in SQLite only. No data is transmitted to any external server.
- PR-02  No analytics, telemetry, or crash reporting is sent off-device.
- PR-03  Microphone is off by default; audio buffers are discarded immediately after recognition.
- PR-04  No voice recordings are written to disk, temporary files, or any storage medium.
- PR-05  The application does not request network access for any core feature.

---

## 4. Data Safety Requirements
- DS-01  SQLite writes use WAL journal mode and explicit transactions to prevent corruption on
         unexpected shutdown.
- DS-02  An automatic database backup is created daily to data/tasks_backup.db (copy on write).
- DS-03  On startup, if the primary database is corrupt (integrity_check fails), the application
         restores from the most recent backup and notifies the user.
- DS-04  All database operations are wrapped in try/except; errors are logged to data/jarvis.log
         and reported to the user via tray notification without crashing the application.

---

## 5. Performance Requirements
- PF-01  CPU usage < 2 % when idle (orb visible, no active timers firing).
- PF-02  RAM < 150 MB steady-state.
- PF-03  UI thread is never blocked; all DB and voice work runs in QThread workers or uses
         non-blocking SQLite calls.
- PF-04  Pulse animation uses a single QPropertyAnimation targeting a custom Q_PROPERTY;
         it is paused (not deleted) when the orb is not visible and resumed when visible.
- PF-05  The reminder QTimer fires every 60 seconds (not every second).
- PF-06  Task panel clock updates every 1 second only while the panel is open.
- PF-07  Dashboard weekly chart is rendered once and cached as QPixmap; redrawn only on data change.
- PF-08  Smooth animations target 60 fps; duration ≤ 300 ms for panel slide, 600 ms for orb pulse cycle.

---

## 6. Reliability Requirements
- RL-01  The application handles missing optional dependencies (vosk, winotify, PyAudio) gracefully,
         logging a warning and disabling the dependent feature rather than crashing.
- RL-02  The PID lock file is removed on clean exit; a stale lock (process not running) is overwritten.
- RL-03  The voice listener thread catches all exceptions internally and emits an error signal;
         it does not crash the application.
- RL-04  On first launch, the database schema is created automatically; no manual setup is required.
- RL-05  Settings that fail validation (e.g. corrupt value) revert to their documented default.
