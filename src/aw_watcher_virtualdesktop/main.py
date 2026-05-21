import logging
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from aw_core.models import Event
from aw_core.dirs import get_log_dir
from aw_client import ActivityWatchClient
import winreg

try:
    from .config import parse_args
except ImportError:
    from config import parse_args

logger = logging.getLogger(__name__)


def get_current_desktop_from_registry(registry_path: str) -> str | None:
    """
    Read the currently active virtual desktop GUID from the Windows registry.

    Windows stores the GUID as raw bytes in little-endian format, so we use
    uuid.UUID(bytes_le=...) to convert it to the correct GUID string.
    """
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, registry_path) as key:
            desktop_id, _ = winreg.QueryValueEx(key, "CurrentVirtualDesktop")
            if isinstance(desktop_id, bytes):
                return str(uuid.UUID(bytes_le=desktop_id)).upper()
            return desktop_id
    except OSError as e:
        logger.error(f"Could not read active desktop from registry: {e}")
        return None


def get_desktop_name_from_registry(desktop_id: str, registry_path: str) -> str | None:
    """
    Look up the human-readable name of a virtual desktop by its GUID.

    The registry stores one subkey per desktop named after its GUID.
    If the desktop has no custom name set, returns None.
    """
    if not desktop_id:
        return None

    target = desktop_id.strip("{}").upper()

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, registry_path) as key:
            num_subkeys, _, _ = winreg.QueryInfoKey(key)
            for i in range(num_subkeys):
                subkey_name = winreg.EnumKey(key, i)
                if subkey_name.strip("{}").upper() == target:
                    with winreg.OpenKey(key, subkey_name) as subkey:
                        try:
                            name, _ = winreg.QueryValueEx(subkey, "Name")
                            return name
                        except OSError:
                            # Desktop exists but has no custom name assigned
                            return None
    except OSError as e:
        logger.error(f"Could not read desktop name from registry: {e}")

    return None


def build_event(desktop_id: str, desktop_name: str | None) -> Event:
    """Create an ActivityWatch event for the given virtual desktop."""
    return Event(
        timestamp=datetime.now(timezone.utc),
        data={"desktop_id": desktop_id, "desktop_name": desktop_name},
    )


def heartbeat_loop(
    client: ActivityWatchClient,
    bucket_id: str,
    poll_time: float,
    registry_path_desktop: str,
    registry_path_desktops: str,
) -> None:
    """
    Main polling loop. Every poll_time seconds, checks the active virtual desktop
    and sends a heartbeat to ActivityWatch.

    Gap-prevention strategy:
    - We use pulse_time = 2 * poll_time so minor loop delays don't break event merging.
    - On a desktop switch, we immediately send a closing heartbeat for the old desktop
      before sending the opening heartbeat for the new one, avoiding gaps at transitions.

    Exceptions inside the loop are caught and logged rather than crashing the watcher,
    so a transient error (e.g. registry briefly unavailable) is survived gracefully.
    """
    pulse_time = poll_time * 2.0
    last_desktop_id: str | None = None
    last_event: Event | None = None

    while True:
        loop_start = time.monotonic()

        try:
            current_desktop_id = get_current_desktop_from_registry(registry_path_desktop)

            if current_desktop_id is None:
                logger.debug("Unable to fetch virtual desktop, retrying on next poll")
            else:
                current_desktop_name = get_desktop_name_from_registry(
                    current_desktop_id, registry_path_desktops
                )
                logger.debug(f"Current desktop: {current_desktop_name!r} ({current_desktop_id})")

                # On desktop switch: send a final heartbeat for the previous desktop
                # so it is cleanly closed off before the new one starts.
                if last_event is not None and current_desktop_id != last_desktop_id:
                    logger.debug(f"Desktop switched from {last_desktop_id!r} to {current_desktop_id!r}")
                    client.heartbeat(bucket_id, last_event, pulsetime=pulse_time, queued=True)

                current_event = build_event(current_desktop_id, current_desktop_name)
                client.heartbeat(bucket_id, current_event, pulsetime=pulse_time, queued=True)

                last_desktop_id = current_desktop_id
                last_event = current_event

        except Exception:
            # Log the full traceback but keep running – a single failed poll
            # should not bring down the watcher.
            logger.exception("Unexpected error in heartbeat loop, continuing")

        # Sleep for the remainder of the poll interval, compensating for loop overhead
        elapsed = time.monotonic() - loop_start
        time.sleep(max(0.0, poll_time - elapsed))


def setup_logging(verbose: bool = False) -> None:
    """
    Configure logging to write to both a log file and the console.

    The log file is written to the ActivityWatch log directory so it is easy
    to find alongside logs from other watchers. The file is overwritten on
    each start (mode="w") to keep it from growing unboundedly.
    """
    log_dir = Path(get_log_dir("aw-watcher-virtualdesktop"))
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "aw-watcher-virtualdesktop.log"

    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)-8s %(name)s %(message)s",
        handlers=[
            logging.FileHandler(log_file, mode="w", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    logger.info(f"Logging to {log_file}")


def main() -> None:
    args = parse_args()
    setup_logging(verbose=args.verbose)

    logger.info(f"Poll time: {args.poll_time}s")
    logger.info(f"Registry path (desktop): {args.registry_path_desktop}")
    logger.info(f"Registry path (desktops): {args.registry_path_desktops}")

    client = ActivityWatchClient(
        "aw-watcher-virtualdesktop",
        host=args.host,
        port=args.port,
        testing=args.testing,
    )
    bucket_id = f"{client.client_name}_{client.client_hostname}"

    client.create_bucket(bucket_id, "virtualdesktop", queued=True)
    logger.info("aw-watcher-virtualdesktop started")
    client.wait_for_start()

    with client:
        heartbeat_loop(
            client,
            bucket_id,
            poll_time=args.poll_time,
            registry_path_desktop=args.registry_path_desktop,
            registry_path_desktops=args.registry_path_desktops,
        )


if __name__ == "__main__":
    main()