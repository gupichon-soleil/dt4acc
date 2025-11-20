import json

import at

from .proxy_factory import PyATProxyFactory
from ..accelerators.accelerator_impl import AcceleratorImpl
from ..calculations.pyat_calculator import PyAtTwissCalculator, PyAtOrbitCalculator
from ..utils.logger import get_logger
from ..views.shared_view import get_view_instance
from ...custom_epics.utils.bpm_mimicry import BPMMimicry
from pathlib import Path
logger = get_logger()

_DATA_FILE = (
        Path(__file__)
        .resolve()  # .../src/dt4acc/custom_epics/queries_json.py
        .parent
        .parent
        .parent  # .../src/dt4acc/custom_epics/data
        / "custom_epics"
        / "data"
        / "maxiv"
        / "R1_lattice_json_from_pyat.json"
)

def convert_element(elem):
    """Convert a JSON AT dictionary to a pyAT element object."""
    elem = elem.copy()
    cls = elem.pop("Class", None)
    if cls is None:
        return None
    kwargs = elem
    # Remove fields pyAT does not expect as constructor args
    name = kwargs.pop("FamName", cls)

    kwargs.setdefault("family_name", kwargs.get("FamName", "XXX-unknown-family-name"))

    # pyAT constructors expect proper naming
    if cls == "Drift":
        kwargs.setdefault("length",0.0)
        return at.Drift(name=name, **kwargs)

    elif cls == "Marker":
        return at.Marker(name=name, **kwargs)

    elif cls in ["Quadrupole", "Sextupole", "Multipole"]:
        kwargs.setdefault("length",kwargs.get("Length",0.0))
        kwargs.setdefault("poly_b", kwargs.pop("PolynomB"))
        kwargs.setdefault("poly_a", kwargs.pop("PolynomA"))
        return at.Multipole(name=name, **kwargs)

    elif cls == "Corrector":
        kwargs.setdefault("length",0.0)
        # Tood: check if thats correct default
        kwargs.setdefault("kick_angle", kwargs.pop("KickAngle"))
        return at.Corrector(name=name, **kwargs)

    elif cls == "RBend" or cls == "Bend":
        length = kwargs.get("Length")
        kwargs.pop("family_name")
        # kwargs.setdefault("poly_b", kwargs.pop("PolynomB"))
        poly_b = kwargs.pop("PolynomB")
        poly_a = kwargs.pop("PolynomA")
        angle = kwargs.pop("BendingAngle")
        ea = kwargs.pop("EntranceAngle")
        ex = kwargs.pop("ExitAngle")
        # kwargs.setdefault("poly_a", kwargs.pop("PolynomA"))
        # Todo: how to add PolynomB and PolynomA?
        dip = at.Dipole(name, length, angle, EntranceAngle=ea, ExitAngle=ex)
        dip.PolynomB= poly_b
        dip.PolynomA= poly_a
        return dip

    elif cls == "RFCavity":
        kwargs.setdefault("length",kwargs.get("Length"))
        kwargs["voltage"] = kwargs.pop("Voltage")
        kwargs["frequency"] = kwargs.pop("Frequency")
        # todo: check default harmonic number
        kwargs["harmonic_number"] = kwargs.pop("HarmNumber")
        kwargs["energy"] = kwargs.pop("Energy")
        return at.RFCavity(name=name, **kwargs)

    elif cls == "RingParam":
        # This is a special element for metadata.
        # pyAT expects RingParam separately, skip or process as you need.
        return None

    else:
        raise ValueError(f"Unsupported AT Class: {cls}")


class AcceleratorManager:
    """
    Manages the initialization and event subscription of the accelerator.
    Orchestrates interactions, manages configurations,
    and serves as a bridge between core accelerator logic and higher-level application needs.

    Attributes:
        prefix (str): The prefix for PVs (Process Variables).
        accelerator (AcceleratorImpl): Instance of the accelerator implementation.
        view (ResultView): Instance of the result view to handle user interface.
        bpm_mimicry (BPMMimicry): Object to manage BPM data mimicking.
    """

    def __init__(self, prefix):
        """
        Initializes the AcceleratorManager with a given prefix.

        Args:
            prefix (str): The prefix for the PVs in the EPICS system.
            todo: What about tango? do we have/need usage of prefix? we will findout
        """
        self.prefix = prefix
        self.accelerator = None  # Will be initialized in the `initialize` method
        self.view = get_view_instance()  # Shared view instance for displaying results
        self.bpm_mimicry = None  # Placeholder for BPM mimicry instance


    def initialize(self):
        """
        Initializes the accelerator and its required components.

        This method sets up the accelerator, proxies, calculators, and BPMs.
        It also subscribes to relevant events.

        Raises:
            Exception: If initialization fails.
        """
        try:
            # from lat2db.model.accelerator import Accelerator
            # acc_model = Accelerator(file_name ="bessyii_lattice_json.json", from_json= True)

            bessyii_json_file = _DATA_FILE
            # with open(bessyii_json_file, "rt") as fp:
            #     ring_lattice = json.load(fp)
            #
            # converted_ring = []
            # for elem in ring_lattice:
            #     new_elem = convert_element(elem)
            #     if new_elem is not None:
            #         converted_ring.append(new_elem)

            acc_model = at.load_json(bessyii_json_file)
            print("Loaded ring with", len(acc_model), "elements.")
            # acc_model = at.load_json(ring_lattice)

            acc_model.enable_6d()
            # Initialize the accelerator with required components
            self.accelerator = AcceleratorImpl(
                acc_model,
                PyATProxyFactory(lattice_model=None, at_lattice=acc_model),
                PyAtTwissCalculator(acc_model),
                PyAtOrbitCalculator(acc_model)
            )

            # Extract BPM elements from the accelerator and create BPM mimicry
            bpm_names = [elem.FamName for elem in self.accelerator.acc if elem.FamName.startswith("BPM")]
            self.bpm_mimicry = BPMMimicry(prefix=self.prefix, bpm_names=bpm_names)
            # Inject the BPM mimicry into the view instance
            self.view.set_bpm_mimicry(self.bpm_mimicry)
            self.setup_event_subscriptions()

            logger.warning("AcceleratorManager initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize AcceleratorManager: {e}")
            raise

    def setup_event_subscriptions(self):
        """
        Subscribe to accelerator events and bind them to view update methods.

        Ensures that the view receives updates whenever the accelerator produces new data.
        """
        if not self.accelerator:
            logger.error("Accelerator must be initialized before subscribing to events.")

        # Subscriptions
        self.accelerator.on_new_twiss.subscribe(self.view.push_twiss)
        self.accelerator.on_new_orbit.subscribe(self.view.push_orbit)

        self.accelerator.on_changed_value.subscribe(self.view.push_value)
