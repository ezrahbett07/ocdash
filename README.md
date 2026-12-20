# ocdash — opencode Session Dashboard

A custom graphical session browser for [opencode](https://opencode.ai). Browse, search, resume, export, copy commands, and delete past opencode sessions from a clean desktop GUI built with Tkinter.

![ocdash session dashboard — blurred titles](abs.jpg)

## What it does

ocdash reads opencode's local SQLite session database directly and presents it in a two-pane desktop application:

- **Left pane** — a sortable, searchable table of all past sessions (title, last updated, cost, input/output tokens).
- **Right pane** — a detail panel for the selected session showing title, session ID, created/updated timestamps, cost, tokens in/out, and agent.
- **Status bar** — total session count, cumulative cost, and total tokens in/out across the filtered list.

## Features

| Feature | Description |
|---------|-------------|
| **Session list** | All past sessions in a sortable table (#, Title, Updated, Cost, Tokens). Titles longer than 63 chars are truncated with `...`. |
| **Live search** | Filter sessions by title as you type in the Search box. |
| **Project filter** | Filter by project directory via the Project dropdown ("All Projects" by default). |
| **Show subagents** | Toggle to include or hide subagent sessions (filtered out by default). |
| **Sorting** | Sort by "Last Updated" or "Created Date", ascending or descending. Click a column header or use the Sort dropdown + direction button. |
| **Detail panel** | Click any session to view its full details: Title, Session ID, Created, Updated, Cost, Tokens In, Tokens Out, Agent. |
| **Resume** | Launch `opencode --session <id>` to continue a session. The dashboard window hides while opencode runs, then reappears. |
| **Skip Resume** | Launch `opencode -sk -s <id>` to resume a session while skipping its last message. |
| **Export** | Save a session as JSON via `opencode export <id> --output <file>`. Default filename: `session_<first-12-chars-of-id>.json`. |
| **Delete** | Remove a session via `opencode session delete <id>` (with confirmation dialog). |
| **Copy Command** | Copy both resume commands (`opencode -sk -s <id>` and `opencode -s <id>`) to the clipboard. |
| **Stats bar** | Session count, total cost, and total tokens in/out for the currently filtered list. |
| **Settings persistence** | Window geometry, sort field/direction, project filter, and subagent toggle are saved to `~/.config/ocdash/settings.json`. |

## Prerequisites

- **opencode** — installed and used at least once (creates the session database). Must be available in your PATH.
- **Python 3.10+** — with tkinter support (usually bundled; on Linux you may need `python3-tk` / `python3-tkinter`).
- **opencode database** — a SQLite file at `~/.local/share/opencode/opencode.db` (Linux default). On other platforms set the `OPENCODE_DB` environment variable to your database path.

## Installation

### Linux (one command)

```bash
git clone <repo-url> ~/Documents/ocdash
cd ~/Documents/ocdash
./install.sh
```

The installer checks for Python 3 and tkinter, installs tkinter via your package manager if missing (requires `sudo`), and symlinks `ocdash.py` to `~/.local/bin/ocdash`.

After that, run it from anywhere:

```bash
ocdash
```

### Windows / manual

1. Install Python 3.10+ from [python.org](https://python.org). During installation, check **"Add Python to PATH"** and **"tcl/tk and IDLE"** (installs tkinter).
2. Verify tkinter works:

   ```powershell
   python -c "import tkinter; print('tkinter OK')"
   ```

3. Make sure `opencode` is in your PATH and you have used it at least once so the database exists.
4. Point the tool at your opencode database (the default path is Linux-specific):

   ```powershell
   $env:OPENCODE_DB = "<path-to-your-opencode.db>"
   ```

5. Run:

   ```powershell
   cd C:\Users\senior\documents\ocdash
   python ocdash.py
   ```

## Usage

```bash
ocdash
```

### Command-line options

| Flag | Description |
|------|-------------|
| `--help`, `-h` | Show usage help |
| `--version` | Print version |
| `--db` | Print path to the opencode database |
| `--check` | Verify prerequisites are met (database exists and opencode is in PATH) |

### Verify setup

```bash
ocdash --check
```

This checks that:
- The opencode database exists (`~/.local/share/opencode/opencode.db`, or `$OPENCODE_DB` if set)
- The `opencode` binary is available in PATH

## How it works

ocdash reads opencode's local SQLite database directly (`opencode.db`) using only the Python standard library (`sqlite3`, `tkinter`, `subprocess`, `json`, `os`). No external Python packages are required.

All actions delegate to opencode CLI commands:

- **Resume** → `opencode --session <id>`
- **Skip Resume** → `opencode -sk -s <id>`
- **Export** → `opencode export <id> --output <file>`
- **Delete** → `opencode session delete <id>`

## Configuration

User settings are stored in `~/.config/ocdash/settings.json`:

```json
{
  "sort_field": "time_updated",
  "sort_desc": true,
  "project_filter": null,
  "show_subagents": false,
  "window_geometry": "1100x650"
}
```

Settings are saved automatically when you change sort order, project filter, subagent toggle, or close the window.

## Project structure

```
ocdash/
├── ocdash.py       # Main application entry point (CLI flags + prerequisite checks)
├── ui.py           # Tkinter GUI: session list, detail panel, actions
├── db.py           # SQLite database access layer (SessionDB)
├── settings.py     # Persistent user settings (JSON)
├── install.sh      # Linux installer
├── requirements.txt  # Tkinter install notes (no pip packages needed)
├── README.md       # This file
├── abs.jpg  # App preview
└── .gitignore
```

## License

MIT