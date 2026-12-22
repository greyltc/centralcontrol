'''
Platform multiplexer control library.
'''

#from typing import List, Dict
#import warnings

from matplotlib.pylab import pad
from pymodbus.client import ModbusTcpClient
from centralcontrol.logstuff import get_logger


class PlatMux:
    """Ark Metrica platform multiplexer."""

    enabled: bool = False
    _port: int = 502
    _address: str = "127.0.0.1"
    _checkhi: bool = False
    _checklo: bool = False
    _basic_pad: None | int = 0  # basic mode pad selection, 0 is disconnected, None means not in basic mode

    def __enter__(self):
        """Enter the runtime context related to this object."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        """Exit the runtime context related to this object.

        Make sure everything gets cleaned up properly.
        """
        self.disconnect()

    def __init__(self, address: str, timeout: float = 2, expected_muxes: list[str] = [], remap=None, enabled: bool = False):
        """Construct object.

        Parameters
        ----------
        address : str
            IP address or hostname of gateway.
        timeout : int
            Socket timeout in s.
        expected_muxes: list[str] = []
            List of expected muxes slot names. Must be upper case letters only.
        """
        # setup logging
        self.lg = get_logger(".".join([__name__, type(self).__name__]))

        self.lg.debug(f"Initialized with {address=}")

        self._timeout = timeout
        self.enabled = enabled

        if expected_muxes == []:
            self.lg.debug("Expected muxes list is empty!")
        self._expected_muxes = expected_muxes

        self._remap = remap

        if ':' in address:
            address_split = address.split(':')
            self._address = address_split[0]
            self._port = int(address_split[1])
        else:
            self._address = address
            self._port = 502

        self._c = ModbusTcpClient(self._address, port=self._port)

    def connect(self) -> None:
        self.lg.debug("connecting...")
        if self.enabled:
            self._c.connect()
            self.lg.debug(f"Connection made = {self._c.connected}")

    def disconnect(self) -> None:
        try:
            self.lg.debug("disconnecting...")
            self._c.close()
        except Exception as e:
            self.lg.debug(f"Error disconnecting: {e}")

    @property
    def pad(self):
        return self._basic_pad

    @pad.setter
    def pad(self, value: None | int):
        if value != self._basic_pad:
            address = 0  # address 0 is for the basic mode pad selection
            try:
                if value is None:
                    self._c.write_register(address, 0)
                else:
                    self._c.write_register(address, value)
                self._basic_pad = value
            except Exception as e:
                self.lg.debug(f"Error setting pad: {e}")

    @property
    def check_hi(self):
        return self._checkhi

    @property
    def check_lo(self):
        return self._checklo

    @check_hi.setter
    def check_hi(self, value: bool):
        bval = True if value else False
        if bval != self._checkhi:
            address = 1  # address 1 is for the high side contact checker
            try:
                self._c.write_coil(address, bval)
                self._checkhi = bval
            except Exception as e:
                self.lg.debug(f"Error setting check_hi: {e}")

    @check_lo.setter
    def check_lo(self, value: bool):
        bval = True if value else False
        if bval != self._checklo:
            address = 2  # address 2 is for the low side contact checker
            try:
                self._c.write_coil(address, bval)
                self._checklo = bval
            except Exception as e:
                self.lg.debug(f"Error setting check_lo: {e}")

    @property
    def address(self):
        return self._address

    @property
    def port(self):
        return self._port

    @property
    def timeout(self):
        return self._timeout

    @property
    def expected_muxes(self):
        return self._expected_muxes

    def set_mux(self, mux_settings: list[tuple[str, int]] | list[tuple[str, str]]) -> None:
        """program mux with failure recovery logic. returns nothing but raises a value error on failure"""
        if self.enabled:
            if (mux_settings is None) or (mux_settings == []):
                mux_settings = [("OFF", 0)]

            for pixel in mux_settings:
                slot, device = pixel
                if slot.startswith("EXT") or (slot == "OFF"):
                    self.pad = 0
                else:
                    if isinstance(device, int):
                        self.lg.debug(f"Pixel switched with int: {pixel=}")
                        self.pad = device
                    else:
                        raise ValueError(f"Invalid device designator: {device}, of type: " + f"{type(device)}.")
