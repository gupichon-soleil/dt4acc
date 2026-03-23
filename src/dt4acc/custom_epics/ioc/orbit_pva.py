from __future__ import annotations

import getpass
import os
import threading
from typing import Any, Dict, List

from p4p import Type, Value
from p4p.server import Server
from p4p.server.thread import SharedPV

orbit_type = Type([
    ("x", "ad"),  # array of doubles
    ("y", "ad"),  # array of doubles
    ("names", "as"),  # array of strings
    ("found", "?"),  # boolean
    ("x0", "ad"),  # array of doubles
])

initial_data = {
    "x": [],
    "y": [],
    "names": [],
    "found": False,
    "x0": [],
}


class OrbitTwinServer:
    def __init__(self, pv_name: str = ":orbit"):
        self.pv_name = pv_name
        self.pv = SharedPV(initial=Value(orbit_type, initial_data))

        @self.pv.put
        def _handle_put(pv, op):
            # Client put payload as a p4p.Value
            new_value = op.value()

            # Publish the new value to all monitors
            pv.post(new_value)

            # Complete the put request successfully
            op.done()

        self._thread: threading.Thread | None = None

    def start(self) -> None:
        """Start the PVA server in the background."""
        if self._thread and self._thread.is_alive():
            return

        def run_server():
            Server.forever(providers=[{self.pv_name: self.pv}])

        self._thread = threading.Thread(target=run_server, daemon=True)
        self._thread.start()

    def push(self, *, x: List[float], y: List[float], names: List[str], found: bool, x0: List[float]) -> None:
        """Publish a full orbit update from the server side."""
        data = {
            "x": x,
            "y": y,
            "names": names,
            "found": found,
            "x0": x0,
        }
        self.pv.post(Value(orbit_type, data))

    def push_raw(self, data: Dict[str, Any]) -> None:
        """Publish a prebuilt dictionary from the server side."""
        self.pv.post(Value(orbit_type, data))


def main():
    prefix = os.environ.get("DT4ACC_PREFIX", getpass.getuser())
    server = OrbitTwinServer(prefix + ":orbit")
    server.start()

    print(f"Orbit PV server is running on '{prefix}:orbit'")
    print("Press Ctrl+C to stop.")

    try:
        while True:
            threading.Event().wait(1.0)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
