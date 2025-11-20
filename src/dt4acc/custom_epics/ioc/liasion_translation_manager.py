from typing import Dict, Sequence, Mapping, Union
import logging

from bact_twin_architecture.data_model.identifiers import (
    LatticeElementPropertyID,
    DevicePropertyID,
    ConversionID,
)
from bact_twin_architecture.interfaces.liaison_manager import LiaisonManagerBase
from bact_twin_architecture.interfaces.state_conversion import StateConversion
from bact_twin_architecture.interfaces.translator_service import TranslatorServiceBase
from bact_twin_architecture.utils.state_conversion import (
    ConversionManyToOne,
    ConversionManyToOneProxy,
)
from bact_twin_architecture.utils.unit_conversion import (
    LinearUnitConversion,
    EnergyIndependentLinearUnitConversion,
    EnergyIndependentCurveUnitConversion,
)
from bact_twin_architecture.bl.bessyii_yellow_pages import (
    YellowPages,
    bessyii_yellow_pages,
    maxiv_yellow_pages,
)

from dt4acc.core.model.conversion_info import Magnet, CurveBasedConversionInfo
from ..data.querries import get_magnets
from ..data.constants import ring_parameters, cavity_names
from ...core.model.elementmodel import MagnetElementSetup

logger = logging.getLogger("dt4acc")


class LiaisonManager(LiaisonManagerBase):
    def __init__(
        self,
        forward_lut: Mapping[LatticeElementPropertyID, Sequence[DevicePropertyID]],
        inverse_lut: Mapping[DevicePropertyID, Sequence[LatticeElementPropertyID]],
    ):
        self.forward_lut = forward_lut
        self.inverse_lut = inverse_lut

    def forward(self, id_: LatticeElementPropertyID) -> Sequence[DevicePropertyID]:
        return self.forward_lut[id_]

    def inverse(self, id_: DevicePropertyID) -> Sequence[LatticeElementPropertyID]:
        try:
            return self.inverse_lut[id_]
        except KeyError as ke:
            logger.error(
                f"{self.__class__.__name__} I did not find id {id_} in lookup table: {ke}"
            )


class TranslatorService(TranslatorServiceBase):
    def __init__(self, lut: Mapping[ConversionID, StateConversion]):
        self.lut = lut

    def get(self, id_: ConversionID) -> StateConversion:
        try:
            return self.lut[id_]
        except KeyError as ke:
            logger.error(
                f"{self.__class__.__name__}: I did not find id {id_} in lookup table: {ke}"
            )
            od = self.objects_for_device(id_)
            logger.warning(f"{self.__class__.__name__}: For the device I know {od}")
            em = self.objects_for_lat_elem(id_)
            logger.warning(
                f"{self.__class__.__name__}: For the lattice element I know {em}"
            )
            raise ke

    def objects_for_lat_elem(self, id_: ConversionID):
        return {
            key: to
            for key, to in self.lut.items()
            if id_.lattice_property_id.element_name
            == key.lattice_property_id.element_name
        }

    def objects_for_device(self, id_: ConversionID):
        return {
            key: to
            for key, to in self.lut.items()
            if id_.device_property_id.device_name == key.device_property_id.device_name
        }


def remove_id(d: Dict) -> Dict:
    nd = d.copy()
    del d
    del nd["_id"]
    return nd


def magnet_infos_from_db() -> Sequence[MagnetElementSetup]:
    return [Magnet(**remove_id(info)) for info in get_magnets()]


def element_method(element_name: str, yp: YellowPages):
    if element_name in yp.horizontal_steerer_names():
        return "x_kick"
    elif element_name in yp.vertical_steerer_names():
        return "y_kick"
    elif element_name in yp.quadrupole_names():
        return "K"
    elif element_name in yp.sextupole_names():
        return "H"
    else:
        raise AssertionError(f"Don't know how to handle {element_name}")


def extract_host_element_name(element_name: str, yp: YellowPages) -> str:
    if (
        element_name in yp.vertical_steerer_names()
        or element_name in yp.horizontal_steerer_names()
    ):
        return element_name
    return element_name


def construct_energy_independent_linear_conversion(
    slope: float,
) -> EnergyIndependentLinearUnitConversion:
    if slope is None:
        raise AssertionError("Refusing creating linear unit conversion without slope")
    return EnergyIndependentLinearUnitConversion(
        slope=1.0 / slope, intercept=0.0, brho=ring_parameters.brho
    )


def construct_energy_independent_curve_conversion(
    *,
    fwd: CurveBasedConversionInfo,
    bwd: CurveBasedConversionInfo,
) -> EnergyIndependentCurveUnitConversion:

    try:
        fwd["curve"]
    except TypeError:
        raise AssertionError("Forward curve points missing for curve based conversion")

    return EnergyIndependentCurveUnitConversion(
        fwd_points=fwd["curve"], bwd_points=bwd["curve"], brho=ring_parameters.brho
    )


def construct_energy_independent_many_to_one_conversion_curve(
    *,
    fwd: Dict[str, CurveBasedConversionInfo],
    bwd: Dict[str, CurveBasedConversionInfo],
    forward_positive_list: Union[Sequence[str], None],
) -> ConversionManyToOne:
    """

    Todo:
        This shows that the approach for not combining forward and backward
        can be advantages.
        Not every forward conversion has necessarily a backward conversion.
         Thanks to Yoshi for pointing this out
    """
    keys = list(set(list(fwd) + list(bwd)))
    # Todo:
    # revisit if forward and backward should not be separate transforms
    # Need to add implementations of specialised liaison and translation
    # managers that simplify implementing standard cases
    #
    # A forward and backward are now demanded for each key: Now it has to be handled
    # all down the stack if this conversion exists or not.
    # So one only notices that one direction does not exist when the object is
    # evaluated instead when one probes the translation service
    uc = {
        key: construct_energy_independent_curve_conversion(
            fwd=fwd.get(key, None), bwd=bwd.get(key, None)
        )
        for key in keys
    }
    # Todo:
    # revisit if good choice: defaults to all if decleaed as None
    # but also for an emty list ...
    forward_positive_list = forward_positive_list or list(uc)

    return ConversionManyToOne(
        unit_conversions=uc, forward_positive_list=forward_positive_list
    )


def construct_energy_independent_many_to_one_conversion_curve_and_proxies(
    fwd: Dict[str, CurveBasedConversionInfo],
    bwd: Dict[str, CurveBasedConversionInfo],
    main_multipole_name: str,
    forward_positive_list: Union[Sequence[str], None],
) -> Dict[str, ConversionManyToOneProxy]:
    """
    Todo:
        rename main_multipole_name

    Alternatives: identifier? Have a look to the discussion
    at :cls:`ConversionManyToOneProxy`
    """
    uc = construct_energy_independent_many_to_one_conversion_curve(
        fwd=fwd, bwd=bwd, forward_positive_list=forward_positive_list
    )
    d = {
        key: ConversionManyToOneProxy(proxy_to=uc, identifier=main_multipole_name)
        for key in uc.forward_positive_list
    }
    return d


def magnet_type_to_multipole_name(type_name: str) -> str:
    return dict(Quadrupole="normal_quadrupole", Sextupole="normal_sextupole")[type_name]


def build_managers() -> (LiaisonManagerBase, TranslatorServiceBase):
    """A first poor mans implementation of liasion manager and Translation service for BessyII

    Todo:
        Which info is already in database and better obtained from database?
    """
    infos = magnet_infos_from_db()
    yp = maxiv_yellow_pages(infos)
    magnet_types = set([info.type for info in infos])
    # Make sure that names are unique ... everything down the list depends on it
    magnet_names = set([info.name for info in infos])
    if len(list(magnet_names)) != len(infos):
        raise AssertionError(
            "Magnet names seem not to be unique, but is assumption of all further processing"
        )

    power_converter_names = set([info.pc for info in infos])
    power_converter_feeds = {
        pc_name: [info.name for info in infos if info.pc == pc_name]
        for pc_name in power_converter_names
    }

    magnet_lut = {info.name: info for info in infos}
    # todo: check if property must be different for the different magnets ...

    # first for steerers : for AT these are angles applied to the host magnet
    # I use that I know one pc goes to one steerer
    inverse_lut = {
        DevicePropertyID(device_name=info.pc, property="set_current"): (
            LatticeElementPropertyID(element_name=info.name, property="x_kick"),
        )
        for info in infos
        if info.name in yp.horizontal_steerer_names()
    }
    inverse_lut.update(
        {
            DevicePropertyID(device_name=info.pc, property="set_current"): (
                LatticeElementPropertyID(element_name=info.name, property="y_kick"),
            )
            for info in infos
            if info.name in yp.vertical_steerer_names()
        }
    )

    # Test that steerer power converters only feed one before going to the next step
    for key in inverse_lut:
        corr_pc = key.device_name
        magnet_names = power_converter_feeds[corr_pc]
        # TODO:  temporary as all pc names are similar for correctors if we remove the ring and server parameters
        # if len(magnet_names) != 1:
        #     raise AssertionError(
        #         f"Found {magnet_names} magnets on assumed corrector power supply {corr_pc}"
        #     )

    # quadrupoles and sextupoles
    steerer_pc_names = [key.device_name for key in inverse_lut]
    inverse_lut.update(
        {
            DevicePropertyID(device_name=pc_name, property="set_current"): tuple(
                [
                    LatticeElementPropertyID(element_name=magnet_name, property="K")
                    for magnet_name in magnet_names
                    if magnet_name in yp.quadrupole_names()
                ]
            )
            for pc_name, magnet_names in power_converter_feeds.items()
            if pc_name not in steerer_pc_names
        }
    )
    # inverse_lut.update(
    #     {
    #         DevicePropertyID(device_name=pc_name, property="set_current"): tuple(
    #             [
    #                 LatticeElementPropertyID(element_name=magnet_name, property="H")
    #                 for magnet_name in magnet_names
    #                 if magnet_name in yp.sextupole_names()
    #             ]
    #         )
    #         for pc_name, magnet_names in power_converter_feeds.items()
    #         if pc_name not in steerer_pc_names
    #     }
    # )

    inverse_lut.update(
        {
            DevicePropertyID(device_name=pc_name, property="set_current"): tuple(
                [
                    LatticeElementPropertyID(
                        element_name=magnet_name, property="main_strength"
                    )
                    for magnet_name in magnet_names
                ]
            )
            for pc_name, magnet_names in power_converter_feeds.items()
            if pc_name not in steerer_pc_names
        }
    )

    # Add lut for quadrupoles and sextupole
    # Furthermore to feed through the K value ...
    # Todo:
    #     is that appropriate ?
    #     Should one rather use a handler for lattice elements
    quad_updates = dict()
    for axis_name in "x", "y", "K":
        quad_updates.update(
            {
                DevicePropertyID(device_name=info.name, property=axis_name): (
                    LatticeElementPropertyID(
                        element_name=info.name, property=axis_name
                    ),
                )
                for info in infos
                if info.type in ["Sextupole", "Quadrupole"]
            }
        )
    inverse_lut.update(quad_updates)

    # Cavities and master clock
    inverse_lut.update(
        {
            DevicePropertyID(device_name=name, property="frequency"): (
                LatticeElementPropertyID(element_name=name, property="frequency"),
            )
            for name in cavity_names
        }
    )
    inverse_lut.update(
        {
            DevicePropertyID(
                device_name="master_clock", property="reference_frequency"
            ): tuple(
                [
                    LatticeElementPropertyID(element_name=name, property="frequency")
                    for name in cavity_names
                ]
            )
        }
    )

    forward_lut = None
    lm = LiaisonManager(forward_lut=forward_lut, inverse_lut=inverse_lut)

    # todo: this would be the strategy for "single function" magnets as dipoles
    # or sextupoles
    # start to build it for the magnets ... power converter feed
    translator_lut = {
        ConversionID(
            LatticeElementPropertyID(
                element_name=extract_host_element_name(info.name, yp=yp),
                property=element_method(info.name, yp=yp),
            ),
            DevicePropertyID(device_name=info.pc, property="set_current"),
        ):
        # todo: check for the correct conversion
        # check if the curve is the correct one
        construct_energy_independent_curve_conversion(
            fwd=info.forward_curve, bwd=info.backward_curve
        )
        for info in infos
    }
    # add look up for value using main strength for quadrupoles and sextupoles
    # translator_lut.update(
    #    {
    #        ConversionID(
    #            LatticeElementPropertyID(
    #                element_name=extract_host_element_name(info.name, yp=yp),
    #                property="main_strength",
    #            ),
    #            DevicePropertyID(device_name=info.pc, property="set_current"),
    #        ):
    #        # todo: check for the correct conversion
    #        construct_energy_independent_curve_conversion(
    #            fwd=info.forward_curve, bwd=info.backward_curve
    #        )
    #        for info in infos
    #        if info.type in ["Sextupole", "Quadrupole"]
    #    }
    # )

    # todo: this would be the strategy for "combined functions" magnets
    # that are connected to a single power converter
    # **NB** here I select it based if it is tagged as a quadrupole
    # or sextupole.
    # This tagging has to be improved
    #
    # I just do it now as demonstrator how it could be done for a
    # machine as e.g. MAX IV
    #
    # This example is not yet finished as it has only data for the main magnet
    # I did not yet identify the data for the different mutltipoles
    # These should then be contained in the data
    _tl_lut = dict()
    for info in infos:
        if info.type in ["Sextupole", "Quadrupole"]:
            multipole_name = magnet_type_to_multipole_name(info.type)
            proxies = (
                construct_energy_independent_many_to_one_conversion_curve_and_proxies(
                    fwd={multipole_name: info.forward_curve},
                    bwd={multipole_name: info.backward_curve},
                    forward_positive_list=[multipole_name],
                    main_multipole_name=multipole_name,
                )
            )
            # Currently I am only having data for one multipole ...
            # I could register it for each multipole
            # I would then create a different proxy for each of them
            t_proxy = proxies[multipole_name]
            cid = ConversionID(
                LatticeElementPropertyID(
                    element_name=extract_host_element_name(info.name, yp=yp),
                    # property="main_multipoles",
                    property="main_strength",
                ),
                DevicePropertyID(device_name=info.pc, property="set_current"),
            )
            _tl_lut.update({cid: t_proxy})

    # Now let's overwrite the standard way how it is done
    translator_lut.update(_tl_lut)

    axis_updates = dict()
    # start to build it for quadrupoles and sextupoles axes
    for axis_name in "x", "y":
        axis_updates.update(
            {
                ConversionID(
                    lattice_property_id=LatticeElementPropertyID(
                        element_name=info.name, property=axis_name
                    ),
                    device_property_id=DevicePropertyID(
                        device_name=info.name, property=axis_name
                    ),
                ): LinearUnitConversion(slope=1.0, intercept=0.0)
                for info in infos
                if info.type in ["Sextupole", "Quadrupole"]
            }
        )
    translator_lut.update(axis_updates)

    # K and H as requested from the device world ... should it be there?
    translator_lut.update(
        {
            ConversionID(
                lattice_property_id=LatticeElementPropertyID(
                    element_name=info.name, property="K"
                ),
                device_property_id=DevicePropertyID(
                    device_name=info.name, property="K"
                ),
            ): LinearUnitConversion(slope=1.0, intercept=0.0)
            for info in infos
            if info.type in ["Quadrupole"]
        }
    )
    # Todo: questionable if that should be handled here ...
    # view should know what to delegate to the lattice
    translator_lut.update(
        {
            ConversionID(
                lattice_property_id=LatticeElementPropertyID(
                    element_name=info.name, property="H"
                ),
                device_property_id=DevicePropertyID(
                    device_name=info.name, property="H"
                ),
            ): LinearUnitConversion(slope=1.0, intercept=0.0)
            for info in infos
            if info.type in ["Sextupole"]
        }
    )

    # cavities
    translator_lut.update(
        {
            ConversionID(
                lattice_property_id=LatticeElementPropertyID(
                    element_name=name, property="frequency"
                ),
                device_property_id=DevicePropertyID(
                    device_name=name, property="frequency"
                ),
            ): LinearUnitConversion(
                slope=1e-3, intercept=0.0
            )  # BESSY II uses kHz for the cavities clock
            for name in cavity_names
        }
    )

    translator_lut.update(
        {
            ConversionID(
                LatticeElementPropertyID(element_name=name, property="frequency"),
                DevicePropertyID(
                    device_name="master_clock", property="reference_frequency"
                ),
            ): LinearUnitConversion(
                slope=1e-3, intercept=0.0
            )  # BESSY II uses kHz for the master clock
            for name in cavity_names
        }
    )

    tm = TranslatorService(translator_lut)
    return lm, tm


if __name__ == "__main__":
    build_managers()
