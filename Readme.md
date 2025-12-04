
In this project I am developing a custom watcher for ActivityWatch that will monitor the current active virtual desktop in windows. 

The code is an adapted version from [aw-watcher-window](https://github.com/ActivityWatch/aw-watcher-window)

I found the idea to extract the current virtual desktop in this [discussion](https://forum.activitywatch.net/t/log-virtual-desktops-watcher/905/2).

The project is not yet finished. You can test it with:
C:/Users/Krempel/Projekte/aw-watcher-virtualdesktop/.venv/Scripts/python.exe c:/Users/Krempel/Projekte/aw-watcher-virtualdesktop/src/aw-watcher-virtualdesktop/main.py

I tried building the script as an exe, but my endpoint security was deleting it. 

At the moment i have a task that will start the script in the venv at login

The next step of the development will be to make the system read the config. 