
# aw-watcher-virtualdesktop

An [ActivityWatch](https://activitywatch.net/) watcher for Windows 11 virtual desktops. Tracks which virtual desktop is currently active and logs it to ActivityWatch.

## Requirements

- Windows 10/11
- Python 3.10+
- ActivityWatch

## Usage

### Quick start (without installing)

To run the watcher directly from the source without installing:

```powershell
git clone https://github.com/yourname/aw-watcher-virtualdesktop
cd aw-watcher-virtualdesktop
python -m venv .venv
.venv\Scripts\pip install -e .
.venv\Scripts\python src\aw_watcher_virtualdesktop\main.py
```

Make sure ActivityWatch is running before starting the watcher.

### Install from source (permanent)

To install the watcher permanently so it starts automatically with ActivityWatch:

```powershell
git clone https://github.com/yourname/aw-watcher-virtualdesktop
cd aw-watcher-virtualdesktop
pip install .
```

Then add the watcher to your `aw-qt.toml` (usually at `%LOCALAPPDATA%\activitywatch\activitywatch\aw-qt\aw-qt.toml`):

```toml
[aw-qt]
autostart_modules = ["aw-server", "aw-watcher-afk", "aw-watcher-window", "aw-watcher-virtualdesktop"]
```

Restart ActivityWatch – the watcher will now start automatically alongside the other watchers.

### Install from PyPI (coming soon)

```
pip install aw-watcher-virtualdesktop
```

Then add it to `aw-qt.toml` as described above.

## How it works

In this project I am developing a custom watcher for ActivityWatch that will monitor the current active virtual desktop in windows. 

The code is an adapted version from [aw-watcher-window](https://github.com/ActivityWatch/aw-watcher-window)

I found the idea to extract the current virtual desktop in this [discussion](https://forum.activitywatch.net/t/log-virtual-desktops-watcher/905/2).

The watcher reads the currently active virtual desktop from the Windows registry at:

```
HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\VirtualDesktops
```

It sends a heartbeat to ActivityWatch every 5 seconds containing the desktop ID and its human-readable name (if one has been set in Windows settings).

## License

MIT