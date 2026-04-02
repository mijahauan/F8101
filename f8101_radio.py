"""
Icom F8101 Radio Control Module

This module provides a Python interface to control the Icom F8101 HF transceiver
via the CI-V (Computer Interface V) protocol over a serial connection.

Author: Consolidated from IcomF8101.py and f8101.py
License: See LICENSE file
"""

import serial
import sys
import time
from typing import Union, List, Optional
from enum import Enum


class CIVResponse(Enum):
    """CI-V Response codes"""
    OK = 0xFB  # Fine Business - command accepted
    NG = 0xFA  # Fault - command rejected


class F8101Radio:
    """
    Interface to Icom F8101 HF Transceiver via CI-V protocol.
    
    The F8101 uses CI-V address 0x8A by default.
    Serial settings: 38400 baud, 8N1, 2 second timeout
    """
    
    # CI-V Protocol Constants
    PREAMBLE = b'\xfe\xfe'
    POSTAMBLE = b'\xfd'
    CONTROLLER_ADDRESS = 0xE0
    DEFAULT_RADIO_ADDRESS = 0x8A
    
    def __init__(self, port_name: str, civ_address: int = DEFAULT_RADIO_ADDRESS, 
                 timeout: float = 2.0, auto_init: bool = True):
        """
        Initialize connection to F8101 radio.
        
        Args:
            port_name: Serial port device name (e.g., 'COM6', '/dev/ttyUSB0')
            civ_address: CI-V address of the radio (default: 0x8A)
            timeout: Serial port read timeout in seconds (default: 2.0)
            auto_init: Automatically initialize radio to RX mode (default: True)
        
        Raises:
            serial.SerialException: If port cannot be opened
        """
        self.civ_address = civ_address
        self.port_name = port_name
        
        # Open serial port
        self.port = serial.Serial(
            port=port_name,
            baudrate=38400,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=timeout
        )
        
        if auto_init:
            self.rx()  # Ensure radio is in receive mode
    
    def close(self):
        """Close the serial port connection."""
        if self.port and self.port.is_open:
            self.port.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - ensures port is closed."""
        self.close()
    
    def drain(self):
        """Drain and discard any leftover input from the serial buffer."""
        n = self.port.in_waiting
        if n > 0:
            discarded = self.port.read(size=n)
            if n > 10:  # Only log if significant data was discarded
                print(f"Warning: Drained {n} bytes from serial buffer")
    
    def send_command(self, command: List[int], data: bytes = b"") -> Union[bool, bytearray]:
        """
        Send a CI-V command and wait for the response.
        
        Args:
            command: List of command bytes (e.g., [0x03] for read frequency)
            data: Optional data bytes to send with command
        
        Returns:
            - True: Command acknowledged (OK/FB response)
            - False: Command rejected (NG/FA response) or timeout
            - bytearray: Response data for query commands
        
        Example:
            # Read operating frequency
            response = radio.send_command([0x03])
            
            # Set frequency
            freq_data = radio.encode_frequency(14250000)
            radio.send_command([0x1A, 0x35], freq_data)
        """
        self.drain()
        
        # Build CI-V frame: FE FE <radio> E0 <cmd> [data] FD
        frame = self.PREAMBLE
        frame += bytes([self.civ_address, self.CONTROLLER_ADDRESS])
        frame += bytearray(command)
        if data:
            frame += data
        frame += self.POSTAMBLE
        
        # Send command
        self.port.write(frame)
        time.sleep(0.01)  # Small delay for radio processing
        
        # Read response
        return self._read_response(command)
    
    def _read_response(self, sent_command: List[int]) -> Union[bool, bytearray]:
        """
        Read and parse CI-V response from radio.
        
        Expected responses:
        - OK:    FE FE E0 8A FB FD
        - Error: FE FE E0 8A FA FD  
        - Data:  FE FE E0 8A <cmd echo> <data> FD
        """
        buffer = b""
        
        while True:
            byte = self.port.read(size=1)
            if len(byte) == 0:
                # Timeout
                sys.stderr.write(f"F8101 timeout waiting for response to {sent_command}\n")
                return False
            
            buffer += byte
            
            # Look for complete frame
            preamble_pos = buffer.rfind(self.PREAMBLE)
            if preamble_pos != -1 and buffer.endswith(self.POSTAMBLE):
                frame = bytearray(buffer[preamble_pos:])
                
                # Verify frame is from radio to controller
                if len(frame) >= 6 and frame[2] == self.CONTROLLER_ADDRESS and frame[3] == self.civ_address:
                    
                    # Check response type
                    if len(frame) == 6:
                        if frame[4] == CIVResponse.OK.value:
                            return True
                        elif frame[4] == CIVResponse.NG.value:
                            sys.stderr.write(f"F8101 rejected command {sent_command}\n")
                            return False
                    
                    # Data response - verify command echo
                    cmd_bytes = bytearray(sent_command)
                    cmd_start = 4
                    cmd_end = cmd_start + len(cmd_bytes)
                    
                    if frame[cmd_start:cmd_end] == cmd_bytes:
                        # Extract data (between command echo and postamble)
                        data = frame[cmd_end:-1]
                        return data
    
    # ==================== Frequency Methods ====================
    
    def encode_frequency(self, hz: int) -> bytes:
        """
        Encode frequency in Hz to BCD format for CI-V.
        
        Args:
            hz: Frequency in Hertz (e.g., 14250000 for 14.250 MHz)
        
        Returns:
            5-byte BCD encoded frequency
        
        Example:
            14250000 Hz -> b'\\x00\\x00\\x25\\x14\\x00' (little-endian BCD)
        """
        hz = int(hz)
        result = b""
        
        for _ in range(5):
            digit_low = hz % 10
            hz //= 10
            digit_high = hz % 10
            hz //= 10
            result += bytes([digit_high * 16 + digit_low])
        
        return result
    
    def decode_frequency(self, bcd_data: bytearray) -> int:
        """
        Decode BCD frequency data to Hz.
        
        Args:
            bcd_data: 5-byte BCD encoded frequency from radio
        
        Returns:
            Frequency in Hertz
        """
        hz = 0
        multiplier = 1
        
        for byte in bcd_data:
            hz += (byte & 0x0F) * multiplier
            multiplier *= 10
            hz += ((byte >> 4) & 0x0F) * multiplier
            multiplier *= 10
        
        return hz
    
    def get_frequency(self) -> Optional[int]:
        """
        Read current operating frequency.
        
        Returns:
            Frequency in Hz, or None on error
        """
        response = self.send_command([0x03])
        if isinstance(response, bytearray) and len(response) >= 5:
            return self.decode_frequency(response)
        return None
    
    def set_frequency(self, hz: int) -> bool:
        """
        Set operating frequency.
        
        Args:
            hz: Frequency in Hertz (e.g., 14250000 for 14.250 MHz)
        
        Returns:
            True if successful, False otherwise
        """
        freq_data = self.encode_frequency(hz)
        response = self.send_command([0x1A, 0x35], freq_data)
        return response is True
    
    # ==================== Mode Control ====================
    
    def tx(self):
        """
        Switch to transmit mode via ACC PTT.
        This also switches audio input to USB sound card and activates VOX.
        """
        self.send_command([0x1A, 0x37], b"\x00\x02")
    
    def rx(self):
        """Switch to receive mode and release PTT."""
        self.send_command([0x1C, 0x00], b"\x00")  # Release PTT
        self.send_command([0x1A, 0x37], b"\x00\x00")  # TX by PTT (normal mode)
    
    def get_ptt_status(self) -> Optional[int]:
        """
        Get current PTT status.
        
        Returns:
            0x00 for RX, 0x01 for TX, None on error
        """
        response = self.send_command([0x1C, 0x00])
        if isinstance(response, bytearray) and len(response) >= 1:
            return response[0]
        return None
    
    def set_ptt(self, transmit: bool) -> bool:
        """
        Set PTT state.
        
        Args:
            transmit: True to transmit, False to receive
        
        Returns:
            True if successful
        """
        data = b"\x01" if transmit else b"\x00"
        response = self.send_command([0x1C, 0x00], data)
        return response is True
    
    # ==================== Parameter Reading ====================
    
    def read_parameter(self, category: int, item: int) -> Optional[int]:
        """
        Read a parameter using command 0x1A 0x05.
        
        Args:
            category: Parameter category (e.g., 0x03 for various settings)
            item: Parameter item code
        
        Returns:
            16-bit parameter value, or None on error
        """
        response = self.send_command([0x1A, 0x05, category, item])
        if isinstance(response, bytearray) and len(response) >= 2:
            return response[0] + (response[1] << 8)
        return None
    
    def get_tx_rx_mode(self) -> Optional[int]:
        """Get TX/RX mode status (command 0x1A 0x34)."""
        response = self.send_command([0x1A, 0x34])
        if isinstance(response, bytearray) and len(response) >= 2:
            return response[0] + (response[1] << 8)
        return None
    
    def get_tx_status(self) -> Optional[int]:
        """Get TX status (command 0x1A 0x37)."""
        response = self.send_command([0x1A, 0x37])
        if isinstance(response, bytearray) and len(response) >= 2:
            return response[0] + (response[1] << 8)
        return None
    
    def get_tuner_status(self) -> Optional[int]:
        """Get tuner status: 0x00 = on, 0x01 = through."""
        response = self.send_command([0x1C, 0x01])
        if isinstance(response, bytearray) and len(response) >= 1:
            return response[0]
        return None
    
    # ==================== Meter Readings ====================
    
    def get_squelch_level(self) -> Optional[int]:
        """Read squelch level (0x15 0x01)."""
        response = self.send_command([0x15, 0x01])
        if isinstance(response, bytearray) and len(response) >= 2:
            return response[0] + (response[1] << 8)
        return None
    
    def get_s_meter(self) -> Optional[int]:
        """Read S-meter value (0x15 0x02)."""
        response = self.send_command([0x15, 0x02])
        if isinstance(response, bytearray) and len(response) >= 2:
            return response[0] + (response[1] << 8)
        return None
    
    def get_power_meter(self) -> Optional[int]:
        """Read power meter level (0x15 0x11)."""
        response = self.send_command([0x15, 0x11])
        if isinstance(response, bytearray) and len(response) >= 2:
            return response[0] + (response[1] << 8)
        return None
    
    # ==================== Diagnostic Methods ====================
    
    def print_radio_info(self):
        """
        Print comprehensive radio status information.
        Useful for debugging and initial connection verification.
        """
        print(f"\n=== F8101 Radio Status ({self.port_name}) ===")
        
        # Frequency
        freq = self.get_frequency()
        if freq:
            print(f"Frequency: {freq:,} Hz ({freq/1e6:.3f} MHz)")
        
        # TX/RX Mode
        mode = self.get_tx_rx_mode()
        if mode is not None:
            print(f"TX/RX Mode: 0x{mode:04X}")
        
        # TX Status
        tx_status = self.get_tx_status()
        if tx_status is not None:
            print(f"TX Status: 0x{tx_status:04X}")
        
        # PTT
        ptt = self.get_ptt_status()
        if ptt is not None:
            print(f"PTT Status: {'TX' if ptt == 0x01 else 'RX'}")
        
        # Tuner
        tuner = self.get_tuner_status()
        if tuner is not None:
            print(f"Tuner: {'Through' if tuner == 0x01 else 'On'}")
        
        # Parameters via 0x1A 0x05
        params = [
            ("Preamp", 0x03, 0x05),
            ("Tuner", 0x03, 0x14),
            ("PTT Tune", 0x03, 0x15),
            ("Power", 0x03, 0x07),
            ("Noise Blanker", 0x03, 0x01),
            ("Noise Reduction", 0x16, 0x40),
            ("AGC", 0x03, 0x06),
            ("Fan", 0x03, 0x08),
            ("USB Enabled", 0x08, 0x00),
            ("USB Filter", 0x08, 0x02),
            ("USB Source", 0x08, 0x03),
            ("Home", 0x19, 0x04),
        ]
        
        print("\nParameters:")
        for name, cat, item in params:
            value = self.read_parameter(cat, item)
            if value is not None:
                print(f"  {name}: 0x{value:04X}")
        
        # Meters
        squelch = self.get_squelch_level()
        if squelch is not None:
            print(f"\nSquelch: 0x{squelch:04X}")
        
        s_meter = self.get_s_meter()
        if s_meter is not None:
            print(f"S-Meter: 0x{s_meter:04X}")
        
        power = self.get_power_meter()
        if power is not None:
            print(f"Power Meter: 0x{power:04X}")
        
        print("=" * 50)


# Example usage and testing
if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Icom F8101 Radio Control')
    parser.add_argument('port', help='Serial port (e.g., COM6 or /dev/ttyUSB0)')
    parser.add_argument('--address', type=lambda x: int(x, 0), default=0x8A,
                        help='CI-V address (default: 0x8A)')
    parser.add_argument('--freq', type=float, help='Set frequency in MHz')
    parser.add_argument('--info', action='store_true', help='Print radio information')
    
    args = parser.parse_args()
    
    try:
        with F8101Radio(args.port, args.address) as radio:
            if args.info:
                radio.print_radio_info()
            
            if args.freq:
                hz = int(args.freq * 1e6)
                print(f"Setting frequency to {args.freq} MHz...")
                if radio.set_frequency(hz):
                    print("Success!")
                    time.sleep(0.5)
                    actual = radio.get_frequency()
                    if actual:
                        print(f"Verified: {actual/1e6:.3f} MHz")
                else:
                    print("Failed to set frequency")
    
    except serial.SerialException as e:
        print(f"Error opening serial port: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        sys.exit(0)
