from dataclasses import dataclass
from typing import Union, Sequence, Optional


@dataclass
class CurvePoint:
    indep: float
    dep: float


@dataclass
class CurveBasedConversionInfo:
    curve: Sequence[CurvePoint]


@dataclass
class ConversionInfo:
    offset: float
    meta_gain: float
    # Todo: instead of float use a LinearConversionInfo class
    forward: Union[float, CurveBasedConversionInfo]
    backward: Union[float, CurveBasedConversionInfo]

@dataclass
class Magnet:
    type: str
    subtype: str
    name: str
    forward_curve: CurveBasedConversionInfo = None
    backward_curve: CurveBasedConversionInfo = None
    pc: str = ""
    k: Optional[float] = None