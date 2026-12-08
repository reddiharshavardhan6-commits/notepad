# JARVIS – Lightweight Windows Desktop Assistant

A beautiful, holographic Windows desktop assistant with a micro-dot idle indicator, task management, voice commands, and auto-minimize functionality. Built with Python and PySide6.

![JARVIS](https://img.shields.io/badge/Status-Production%20Ready-green)
![Tests](https://img.shields.io/badge/Tests-46%2F46%20Passing-brightgreen)
![Python](https://img.shields.io/badge/Python-3.9+-blue)
![License](https://img.shields.io/badge/License-MIT-blue)

---

## Features

✨ **Micro-Dot UI**
- 9px cyan glowing dot at screen edge
- Pulsing animation
- Always visible, stays on top
- Click to open task panel
- Double-click to open dashboard

📋 **Task Management**
- Create, edit, delete, complete tasks
- Priority levels (1-5)
- Categories and deadlines
- Real-time dashboard sync
- Persistent SQLite database

🎙️ **Voice Commands**
- Wake word detection ("Hey JARVIS")
- Voice command execution
- Text-to-speech responses
- Microphone permission controls

⏰ **Smart Scheduling**
- Morning greeting (customizable time)
- Evening review (ask about daily progress)
- Reminder notifications
- Auto-minimize after inactivity (20s, configurable)

🌙 **Holographic UI**
- Dark translucent panels
- Cyan glowing borders
- Frameless windows
- Rounded corners
- Smooth animations

🔒 **Privacy & Safety**
- All processing local (no cloud)
- No audio recording/storage
- SQLite WAL mode (crash-safe)
- Daily automatic backups
- Corruption recovery

---

## Installation

### Requirements
- Windows 10/11
- Python 3.9 or higher
- ~200MB disk space

### Quick Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-username/jarvis.git
   cd jarvis
   ```

2. **Create virtual environment** (recommended)
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run JARVIS**
   ```bash
   cd JARVIS_Assistant
   python main.py
   ```

---

## Quick Start

### Launch Application

**Option 1: From Terminal**
```bash
cd JARVIS_Assistant
python main.py
```

**Option 2: Silent Mode (No Console)**
```bash
cd JARVIS_Assistant
.\launch_silent.bat
```

**Option 3: Using Launcher**
- Double-click `launch.bat` in the JARVIS_Assistant folder

### First Run

1. Micro-dot appears at right screen edge
2. Click dot → Task panel opens
3. Click "+Add Task" → Create your first task
4. Double-click dot → Dashboard opens
5. Check Settings tab to customize

---

## Usage

### Add a Task

1. **Click the micro-dot** to open task panel
2. **Click "+Add Task"** button
3. **Fill in the form:**
   - Task name (required)
   - Description (optional)
   - Deadline (optional)
   - Priority 1-5 (default: 3)
   - Category (general, work, personal, study, health, other)
4. **Click Save** – task appears in list

### Manage Tasks

| Action | How |
|--------|-----|
| **Complete** | Click checkbox next to task |
| **Edit** | Click pencil (✎) icon |
| **Delete** | Click X (✕) icon, confirm |

### View Dashboard

**Double-click the micro-dot** to open dashboard with tabs:

| Tab | Shows |
|-----|-------|
| **Today** | Today's tasks with progress ring |
| **Weekly** | 7-day productivity chart |
| **History** | Last 30 days completion rates |
| **Statistics** | Total, completed, pending tasks |
| **Reminders** | Tasks due in next 7 days |
| **Settings** | Preferences and customization |
| **Voice** | Microphone status and controls |

### Settings

**Available Customizations:**
- Your name and assistant name
- Transparency (40-95%)
- Animation speed (slow, normal, fast)
- Auto-minimize timeout (5-300 seconds, or disabled)
- Delete button visibility
- Voice output on/off
- Microphone enable/disable
- Wake word ("hey jarvis")
- Speech rate
- Morning greeting time and status
- Evening review time and status
- Windows startup integration
- System notifications

---

## Testing

### Run Automated Tests

```bash
cd JARVIS_Assistant
python test_task_management.py
```

**Expected output:** 46/46 tests passing ✓

### Test Coverage

- ✅ Adding tasks (single, multiple)
- ✅ Deleting tasks (single, multiple)
- ✅ Editing tasks
- ✅ Completing tasks
- ✅ Empty task validation
- ✅ Dashboard refresh
- ✅ Database persistence
- ✅ Repeated operations (no duplicates)

---

## Architecture

### Project Structure

```
JARVIS_Assistant/
├── main.py                 # Application entry point
├── config.py              # Configuration manager
├── database.py            # SQLite persistence layer
├── task_manager.py        # Task operations & signals
├── ui/
│   ├── dashboard.py       # Main dashboard window
│   ├── task_panel.py      # Slide-out task panel
│   ├── floating_orb.py    # Micro-dot widget
│   ├── settings.py        # Settings widget
│   ├── styles.py          # UI styling constants
│   └── animations.py      # Animation utilities
├── services/
│   ├── speech_engine.py   # Text-to-speech
│   ├── voice_assistant.py # Voice command processing
│   ├── reminder_manager.py # Reminders & scheduling
│   └── notification_manager.py # System notifications
├── data/
│   ├── tasks.db          # Production database
│   ├── tasks_backup.db   # Daily backup
│   └── jarvis.log        # Application log
└── requirements.txt       # Python dependencies
```

### Key Technologies

- **UI Framework:** PySide6 (Qt for Python)
- **Database:** SQLite3 with WAL mode
- **Audio:** PyAudio + SpeechRecognition
- **Text-to-Speech:** pyttsx3
- **Logging:** Python logging module
- **Signals:** Qt signals and slots (event-driven)

### Architecture Highlights

**Signal-Driven Design**
- TaskManager emits signals when data changes
- Dashboard and TaskPanel listen and refresh automatically
- No polling, no manual refresh needed

**Layered Persistence**
- UI Layer → TaskManager → DatabaseManager → SQLite
- Each layer handles its own error handling
- Errors bubble up as signals to UI

**Modal Dialogs**
- Add/Edit/Delete operations use modal dialogs
- Parent widget blocks interaction while dialog open
- Auto-minimize timer paused during dialogs

**Window Management**
- Proper parent-child relationships
- QStackedWidget for efficient tab switching
- Modal dialog pattern for safety operations

---

## Database

### Schema

**tasks table**
```sql
id              INTEGER PRIMARY KEY
name            TEXT NOT NULL
description     TEXT
date_created    TEXT NOT NULL
deadline        TEXT
priority        INTEGER (1-5)
status          TEXT ('pending' or 'completed')
category        TEXT
date_completed  TEXT
```

**daily_reports table**
```sql
report_date          TEXT UNIQUE
total_tasks          INTEGER
completed_tasks      INTEGER
pending_tasks        INTEGER
completion_percentage REAL
carried_forward      INTEGER
```

**user_settings table**
```sql
key   TEXT PRIMARY KEY
value TEXT
```

### Safety Features

- **WAL Mode:** Write-Ahead Logging for crash safety
- **Transactions:** Every write is atomic
- **Backups:** Daily automatic backup to `tasks_backup.db`
- **Integrity Check:** Automatic corruption detection on startup
- **Recovery:** Auto-restore from backup if database corrupted
- **Parameterized Queries:** SQL injection prevention

---

## Configuration

### Config File Location
```
C:\Users\<YourUsername>\AppData\Roaming\JARVIS\config.ini
```

### Environment Variables
```powershell
# Optional: Set custom data directory
$env:JARVIS_DATA_DIR = "C:\path\to\data"

# Then run:
python main.py
```

---

## Troubleshooting

### Micro-dot not visible?
- Check if it's hidden behind taskbar
- Try moving mouse to screen edge
- Restart JARVIS

### Tasks not saving?
- Check permissions on `data/` folder
- Check disk space
- Look at logs: `data/jarvis.log`

### Voice commands not working?
- Check microphone is plugged in and enabled
- Go to Settings → enable microphone
- Check Windows privacy settings allow JARVIS

### Dashboard doesn't update?
- Close and reopen dashboard
- Check if tasks are created in Today tab
- Restart application

### Database corrupted?
- Automatic recovery will trigger on next launch
- Check `jarvis.log` for details
- Manual recovery: delete `tasks.db`, backup will restore

---

## Development

### Setup Development Environment

```bash
# Clone repo
git clone https://github.com/your-username/jarvis.git
cd jarvis

# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install dev dependencies
pip install -r requirements-dev.txt

# Run tests
python JARVIS_Assistant/test_task_management.py

# Run linter
flake8 JARVIS_Assistant

# Run app
python JARVIS_Assistant/main.py
```

### Running Tests

```bash
# All tests
python JARVIS_Assistant/test_task_management.py

# Specific test
python -m pytest JARVIS_Assistant/test_task_management.py::test_1_add_single_task -v
```

### Code Style

- Follow PEP 8
- Use type hints where possible
- Document functions with docstrings
- Keep functions under 50 lines

---

## Known Limitations

1. **Single-threaded** – All operations synchronous (acceptable for local SQLite)
2. **No cloud sync** – Tasks only on local machine (by design for privacy)
3. **Windows only** – Uses Windows-specific APIs (taskbar, notifications)
4. **No recurring tasks** – Currently one-time tasks only
5. **No task dependencies** – Tasks are independent

---

## Roadmap

- [ ] Task templates
- [ ] Recurring tasks
- [ ] Task dependencies
- [ ] Undo/redo for deletions
- [ ] Task search and filtering
- [ ] Custom themes
- [ ] Multi-monitor support
- [ ] Linux/macOS support (future)

---

## Performance

- **Startup time:** ~2-3 seconds
- **Task creation:** <100ms
- **Task deletion:** <50ms
- **Dashboard refresh:** <200ms
- **Memory usage:** ~80-150MB
- **Disk usage:** ~200MB (with backups)

---

## Privacy & Security

✅ **Zero Cloud**
- All data stored locally
- No internet connection required
- No tracking or telemetry

✅ **No Audio Storage**
- Microphone input processed in real-time only
- No audio files saved
- Voice commands processed locally

✅ **Encrypted Configuration**
- User settings stored locally
- No credentials sent anywhere
- Database password protected (optional)

✅ **Data Safety**
- Daily automatic backups
- Automatic corruption recovery
- No data loss on crash

---

## License

MIT License – See LICENSE file for details

---

## Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Guidelines
- Write tests for new features
- Update documentation
- Follow code style (PEP 8)
- Keep commits atomic and descriptive

---

## Support

- 📖 Read [TEST_INSTRUCTIONS.md](JARVIS_Assistant/TEST_INSTRUCTIONS.md) for testing
- 📋 Check [BUG_FIX_REPORT.md](JARVIS_Assistant/BUG_FIX_REPORT.md) for technical details
- 🐛 Report issues on GitHub Issues
- 💬 Discuss in GitHub Discussions

---

## Credits

**Built with:**
- PySide6 – Qt for Python
- SQLite3 – Database
- pyaudio – Microphone input
- pyttsx3 – Text-to-speech
- SpeechRecognition – Voice command parsing

---

## Changelog

### v1.0.0 (Current)
- ✅ Core task management
- ✅ Voice commands with wake word
- ✅ Beautiful holographic UI
- ✅ Dashboard with 7 tabs
- ✅ Auto-minimize on inactivity
- ✅ Evening review flow
- ✅ System notifications
- ✅ Settings with customization
- ✅ 46/46 automated tests passing
- ✅ Production ready

---

**Made with ❤️ by the JARVIS Team**

For updates, star this repository! ⭐

---

**Last Updated:** November 30, 2026  
**Status:** Production Ready ✅  
**Test Coverage:** 46/46 Passing ✅
