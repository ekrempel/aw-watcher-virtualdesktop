import argparse
from aw_core.config import load_config_toml

default_config = """
[aw-watcher-virtualdesktop]
poll_time = 5.0
registry_path_desktop = "SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Explorer\\\\VirtualDesktops"
registry_path_desktops = "SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Explorer\\\\VirtualDesktops\\\\Desktops"
"""


def load_config():
    return load_config_toml("aw-watcher-virtualdesktop", default_config)["aw-watcher-virtualdesktop"]


def parse_args():
    config = load_config()

    parser = argparse.ArgumentParser(
        description="An ActivityWatch watcher for Windows virtual desktops."
    )
    parser.add_argument("--host", dest="host")
    parser.add_argument("--port", dest="port")
    parser.add_argument("--testing", dest="testing", action="store_true")
    parser.add_argument("--verbose", dest="verbose", action="store_true")
    parser.add_argument(
        "--poll-time",
        dest="poll_time",
        type=float,
        default=config["poll_time"],
        help="How often to poll the active virtual desktop in seconds (default: 5.0).",
    )
    parser.add_argument(
        "--registry-path-desktop",
        dest="registry_path_desktop",
        default=config["registry_path_desktop"],
        help="Registry path for reading the currently active virtual desktop GUID.",
    )
    parser.add_argument(
        "--registry-path-desktops",
        dest="registry_path_desktops",
        default=config["registry_path_desktops"],
        help="Registry path for reading virtual desktop names.",
    )

    return parser.parse_args()