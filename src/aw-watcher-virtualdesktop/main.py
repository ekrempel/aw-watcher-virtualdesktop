import logging
import time
from datetime import datetime, timezone
import winreg
from aw_core.models import Event
from aw_client import ActivityWatchClient

logger = logging.getLogger(__name__)

def get_current_desktop_from_registry():
    """Retrieve the current desktop ID from the registry."""
    try:
        # This was the path in W10
        #registry_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\SessionInfo\1\VirtualDesktops"
        registry_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\VirtualDesktops"
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, registry_path)
        desktop_id, _ = winreg.QueryValueEx(key, "CurrentVirtualDesktop")
        return desktop_id.hex() if isinstance(desktop_id, bytes) else desktop_id
    except Exception as e:
        logger.error(f"Could not find the active desktop in the registry: {e}")
        return None
    finally:
        key.Close()

def get_desktop_name_from_registry(desktop_id):
    """Retrieve the human-readable name of the desktop from the registry."""
    try:
        registry_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\VirtualDesktops\Desktops"
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, registry_path)
        desktop_id_suffix = (desktop_id[-12:].upper() + "}").encode()

        for i in range(winreg.QueryInfoKey(key)[0]):
            subkey_name = winreg.EnumKey(key, i)
            if subkey_name.encode().endswith(desktop_id_suffix):
                subkey = winreg.OpenKey(key, subkey_name)
                try:
                    desktop_name, _ = winreg.QueryValueEx(subkey, "Name")
                    return desktop_name
                finally:
                    subkey.Close()
        return None
    except Exception as e:
        logger.error(f"Could not find the right name for the current desktop in the registry: {e}")
        return None
    finally:
        key.Close()

def main():
    poll_time = 5.0
    logging.basicConfig(level=logging.INFO)

    client = ActivityWatchClient("aw-watcher-virtualdesktop")

    bucket_id = f"{client.client_name}_{client.client_hostname}"
    event_type = "virtualdesktop"

    client.create_bucket(bucket_id, event_type, queued=True)

    logger.info("aw-watcher-virtualdesktop started")
    client.wait_for_start()

    with client:
        heartbeat_loop(client, bucket_id, poll_time)

def heartbeat_loop(client, bucket_id, poll_time):
    last_desktop_id = None

    while True:
        current_desktop_id = None
        current_desktop_id = get_current_desktop_from_registry()
        current_desktop = get_desktop_name_from_registry(current_desktop_id)
        logger.debug(f"Current Desktop name: {current_desktop}")

        if current_desktop_id is None:
            logger.debug("Unable to fetch virtualdesktop, trying again on next poll")
        else:
            now = datetime.now(timezone.utc)
            data = {"desktop_id": current_desktop_id, "desktop_name": current_desktop}
            current_desktop_event = Event(timestamp=now, data=data)

            client.heartbeat(bucket_id, current_desktop_event, pulsetime=poll_time + 1.0, queued=True)
            last_desktop_id = current_desktop_id

        time.sleep(poll_time)

if __name__ == "__main__":
    main()