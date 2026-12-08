# J.A.R.V.I.S. – Implementation Task List

## Stage 1 – Floating Transparent JARVIS Orb
- [x] T-01  Create project skeleton (directories, __init__ files, requirements.txt)
- [x] T-02  Implement database.py – schema creation, CRUD helpers
- [x] T-03  Implement config.py – settings read/write with defaults
- [x] T-04  Implement ui/styles.py – colour palette, QSS strings, glow factory
- [x] T-05  Implement ui/animations.py – pulse, slide, fade animation helpers
- [x] T-06  Implement ui/floating_orb.py – transparent draggable pulsing orb
- [x] T-07  Implement main.py – QApplication bootstrap, tray icon, orb launch
- [x] T-08  Run & test Stage 1: orb visible, transparent, draggable, stays on top

## Stage 2 – Expandable Holographic Task Panel
- [x] T-09  Implement ui/task_panel.py – slide-out panel with greeting, clock, task list skeleton
- [x] T-10  Wire orb click → panel expand/collapse animation
- [x] T-11  Run & test Stage 2: panel slides in/out, clock ticks, transparent glass look

## Stage 3 – Task Creation and Management
- [x] T-12  Implement task_manager.py – signals, CRUD, today/weekly queries
- [x] T-13  Add task row widget to task_panel.py (checkbox, name, priority dot, deadline)
- [x] T-14  Implement Add Task dialog (inline in panel or small modal)
- [x] T-15  Implement Edit / Delete / Complete task actions
- [x] T-16  Implement progress ring repaint on task status change
- [x] T-17  Run & test Stage 3: add, edit, delete, complete tasks; ring updates

## Stage 4 – SQLite Integration
- [x] T-18  Verify tasks persist after app restart
- [x] T-19  Implement daily_reports table writes after evening review
- [x] T-20  Run & test Stage 4: restart app, tasks re-appear

## Stage 5 – Voice Assistant
- [x] T-21  Implement speech_engine.py – pyttsx3 QThread wrapper
- [x] T-22  Implement voice_assistant.py – listen loop, wake word, command dispatch
- [x] T-23  Wire voice commands to task_manager actions
- [x] T-24  Add microphone status indicator to orb
- [x] T-25  Run & test Stage 5: speak wake word → JARVIS responds; basic commands work

## Stage 6 – Evening Task Reminders
- [x] T-26  Implement reminder_manager.py – QTimer minute checker
- [x] T-27  Wire morning trigger → orb expand + TTS greeting
- [x] T-28  Wire evening trigger → evening review dialog in task_panel
- [x] T-29  Implement Move-to-Tomorrow logic in task_manager
- [x] T-30  Run & test Stage 6: advance system clock, verify triggers fire

## Stage 7 – Daily Productivity Dashboard
- [x] T-31  Implement ui/dashboard.py – full frameless translucent window
- [x] T-32  Implement weekly bar chart (custom QPainter)
- [x] T-33  Implement Statistics tab (completion rates, streaks)
- [x] T-34  Implement History tab (past daily reports)
- [x] T-35  Implement Reminders tab (upcoming deadlines)
- [x] T-36  Implement Settings tab → ui/settings.py
- [x] T-37  Run & test Stage 7: all dashboard tabs functional

## Stage 8 – Windows Startup Integration
- [x] T-38  Implement registry startup helper in config.py
- [x] T-39  Implement notification_manager.py – winotify / tray fallback
- [x] T-40  Wire deadline notifications
- [x] T-41  Run & test Stage 8: startup entry exists in registry, notifications appear
- [x] T-42  Final integration test: full flow morning → tasks → evening → report
