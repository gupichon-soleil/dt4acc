from typing import List, Optional

from pydantic import BaseModel
from pydantic.dataclasses import dataclass


class Point(BaseModel):
    dep: float
    indep: float


class Harmonic(BaseModel):
    number: int

    def as_name(self):
        return {2: "normal_quadrupole", 3: "normal_sextupole"}[self.number]


class Curve(BaseModel):
    curve: List[Point]
    harmonic: Harmonic


class MagnetElementSetup(BaseModel):
    magnetic_strength: float
    curves: List[Curve]
    name: str
    uuids: List[str]
    k: Optional[float] = None
    pc: Optional[str]
    subtype: Optional[str]
    type: Optional[str]

    def order(self) -> int:
        """return order in European Convention
        """
        magnet_order = dict(bend=1, quadrupole=2, sextupole=3, octupole=4, steerer=1, multipole=5)
        return magnet_order[self.type.lower()]


@dataclass
class PowerConverterElementSetup:
    type: str
    name: str
