from dataclasses import dataclass

cavity_names = ["R1-D100101CAB03/RF/Nutaq-01"]#, "R1-D100101CAB03/RF/Nutaq-01/Diag_PhCavLoopsA", "CAVH2T8R", "CAVH1T8R"]
#bessy ii defaults

@dataclass
class Ringparameters:
    freq: float
    brho: float
    energy: float

ring_parameters = Ringparameters(freq=0.0, brho=5.67229387129245, energy=1.7e9)

special_pvs = {
    "bpm_pv": "MDIZ2T5G",
    "master_clock": "R1-D100101/RF/MO-01",
    "current": "MDIZ3T5G",
}

@dataclass
class Config:
    n_elements : int

config = Config(n_elements=1500)
