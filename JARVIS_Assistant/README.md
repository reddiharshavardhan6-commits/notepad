# J.A.R.V.I.S. – Personal Desktop Assistant

A lightweight, transparent holographic Windows desktop assistant for daily task management.

---

## Quick Start

### Step 1 – Install dependencies (run once)

Double-click **`setup.bat`** — or run this in a terminal inside the project folder:

```bat
pip install PySide6 pyttsx3 SpeechRecognition psutil winotify pywin32
```

> PyAudio is needed for voice input. If the above doesn't install it automatically:
> ```bat
> pip install PyAudio
> ```
> If PyAudio fails, download the matching `.whl` from
> https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio and install with:
> ```bat
> pip install PyAudio‑0.2.14‑cpXX‑cpXX‑win_amd64.whl
> ```

### Step 2 – Launch

Double-click **`launch.bat`**  
or run:
```bat
python main.py
```

A small **glowing cyan orb** will appear at the right edge of your screen.

---

## How to Use

| Action | Result |
|--------|--------|
| **Click the orb** | Opens / closes the holographic task panel |
| **Double-click the orb** | Opens the full dashboard |
| **Drag the orb** | Move it anywhere on screen (position is saved) |
| **System tray icon** | Right-click for Show/Hide, Dashboard, Settings, Exit |

### Task Panel
- Shows today's greeting, live clock, and task list
- Click **＋ Add Task** to create a task (name, description, deadline, priority)
- Tick the checkbox to complete a task
- Click ✎ to edit, ✕ to delete

### Full Dashboard
Seven tabs: **Today · Weekly · History · Statistics · Reminders · Settings · Voice**

---

## Voice Assistant

**Disabled by default** (privacy). To enable:

1. Open Dashboard → Settings tab
2. Check **Enable microphone (voice commands)**
3. Click **Save Settings**
4. Say **"Hey JARVIS"** to wake the assistant

### Voice Commands
| Say | Action |
|-----|--------|
| `hey jarvis add task <name>` | Adds a new task |
| `hey jarvis show today's tasks` | Reports pending count |
| `hey jarvis mark <name> completed` | Completes matching task |
| `hey jarvis how many tasks are pending` | Reports pending count |
| `hey jarvis show my productivity` | Reports today's completion % |
| `hey jarvis open dashboard` | Opens the dashboard |
| `hey jarvis minimize` | Hides the panel |

> **Privacy:** Audio is processed in memory only. Nothing is saved to disk.
> Vosk offline engine is used if installed; otherwise falls back to Google (requires internet).

---

## Settings

Open Dashboard → **Settings** tab, or right-click tray → Settings.

| Setting | Default | Notes |
|---------|---------|-------|
| Transparency | 85% | 40–95% |
| Animation Speed | Normal | Slow / Normal / Fast |
| Voice Output (TTS) | Off | Uses pyttsx3 (offline) |
| Microphone | Off | Enable manually |
| Morning Greeting | 08:00 | Expands orb, speaks greeting |
| Evening Review | 20:00 | Reviews unfinished tasks |
| Start with Windows | Off | Adds registry entry |
| Notifications | On | Windows toast notifications |

---

## Project Structure

```
JARVIS_Assistant/
├── main.py                  Entry point, app wiring, tray icon
├── database.py              SQLite layer (WAL mode, auto-backup)
├── config.py                Settings manager, Windows registry startup
├── task_manager.py          Task CRUD with Qt signals
├── speech_engine.py         pyttsx3 TTS in background thread
├── voice_assistant.py       Wake-word listener in background thread
├── reminder_manager.py      QTimer-based morning/evening/deadline triggers
├── notification_manager.py  Windows toast / tray notifications
├── ui/
│   ├── floating_orb.py      Transparent pulsing orb widget
│   ├── task_panel.py        Slide-out holographic task panel
│   ├── dashboard.py         Full productivity dashboard
│   ├── settings.py          Settings form widget
│   ├── animations.py        Reusable animation helpers
│   └── styles.py            Colour palette and QSS stylesheets
├── data/
│   ├── tasks.db             SQLite database (created on first run)
│   ├── tasks_backup.db      Daily automatic backup
│   └── jarvis.log           Application log
├── setup.bat                One-click dependency installer
├── launch.bat               Normal launcher (shows console)
└── launch_silent.bat        Silent launcher (no console, for startup)
```

---

## Privacy & Data Safety

- All data is stored **locally** in `data/tasks.db`
- **No data is sent to any server** — no analytics, no telemetry
- Voice audio is processed in RAM only; **never written to disk**
- Microphone is **off by default**
- Database uses WAL journal mode; automatic daily backup to `tasks_backup.db`
- Corrupt database is auto-restored from backup on startup

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Orb not visible | Check system tray → Show/Hide Orb |
| Transparent areas show white | Ensure Windows Aero/transparency effects are enabled |
| Voice not working | Enable microphone in Settings; check PyAudio is installed |
| TTS silent | Enable "Voice Output" in Settings |
| Notifications not appearing | Enable in Settings; check Windows Focus Assist |
| App won't start | Check `data\jarvis.log` for the error message |
| Duplicate instances | Delete `data\jarvis.pid` if the app crashed previously |

---

## Stopping JARVIS

Right-click the **system tray icon** → **Exit JARVIS**  
This cleanly stops all background threads and removes the PID lock file.
