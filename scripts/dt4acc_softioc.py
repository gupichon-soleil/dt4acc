import getpass
import logging
import os

logging.basicConfig(level=logging.WARNING)

from dt4acc.custom_epics.ioc.server import main as softioc_main
from dt4acc.custom_epics.ioc.orbit_pva import OrbitTwinServer

if __name__ == "__main__":
    prefix = os.environ.get("DT4ACC_PREFIX", getpass.getuser())

    orbit_server = OrbitTwinServer(prefix + ":ORBITCC:rdBpm")
    orbit_server.start()

    softioc_main()
