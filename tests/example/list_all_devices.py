#!/usr/bin/env python3
"""
Delete all Tango devices from the Tango database.

Use with care. This removes device entries from the database.
"""

import os
import sys

try:
    from tango import Database
except ImportError:
    print("PyTango not available. Install it with: pip install PyTango")
    sys.exit(1)


def get_db() -> Database:
    tango_host = os.environ.get("TANGO_HOST")
    if not tango_host:
        raise RuntimeError("TANGO_HOST environment variable is not set")
    return Database()


def main() -> None:
    try:
        db = get_db()
        db.get_info()
        print(f"Connected to Tango database at {os.environ.get('TANGO_HOST')}")
    except Exception as e:
        print(f"Cannot connect to Tango database: {e}")
        sys.exit(1)

    try:
        devices = db.get_device_name("*", "*")
        devices = [str(d) for d in devices] if devices else []
    except Exception as e:
        print(f"Failed to read device list: {e}")
        sys.exit(1)

    if not devices:
        print("No devices found.")
        return

    print(f"Found {len(devices)} devices. Deleting them now...")

    deleted = 0
    failed = 0

    for device in devices:
        try:
            print(f"Deleting {device}")
            db.delete_device(device)
            deleted += 1
        except Exception as e:
            print(f"Failed to delete {device}: {e}")
            failed += 1

    print("\nDone.")
    print(f"Deleted: {deleted}")
    print(f"Failed : {failed}")


if __name__ == "__main__":
    main()