"""
F8101 Command Implementation Module

Provides high-level methods for all F8101 commands from the CSV file.
This module extends the basic F8101Radio class with user-friendly methods
for every documented command.

Author: F8101 Control Project
License: See LICENSE file
"""

from typing import Optional, Tuple
from f8101_radio import F8101Radio


class F8101Extended(F8101Radio):
    """
    Extended F8101 interface with all documented commands.
    Inherits from F8101Radio and adds high-level methods for every command.
    """
    
    # ==================== VFO and Memory ====================
    
    def select_vfo_a(self) -> bool:
        """Select VFO A."""
        return self.send_command([0x07, 0x00]) is True
    
    def select_vfo_b(self) -> bool:
        """Select VFO B."""
        return self.send_command([0x07, 0x01]) is True
    
    def select_memory_mode(self) -> bool:
        """Select memory mode."""
        return self.send_command([0x08]) is True
    
    def get_frequency_range(self) -> Optional[Tuple[int, int]]:
        """
        Read upper and lower frequency limits.
        Returns: (lower_hz, upper_hz) or None
        """
        response = self.send_command([0x02])
        if isinstance(response, bytearray) and len(response) >= 10:
            lower = self.decode_frequency(response[0:5])
            upper = self.decode_frequency(response[5:10])
            return (lower, upper)
        return None
    
    # ==================== Scan ====================
    
    def scan_start(self) -> bool:
        """Start scanning."""
        return self.send_command([0x0E, 0x01]) is True
    
    def scan_stop(self) -> bool:
        """Stop scanning."""
        return self.send_command([0x0E, 0x00]) is True
    
    # ==================== Audio ====================
    
    def set_af_level(self, level: int) -> bool:
        """
        Set AF (audio) level.
        Args:
            level: 0-255 (0=min, 255=max)
        """
        if not 0 <= level <= 255:
            return False
        low = level % 10
        high = (level // 10) % 10
        hundreds = level // 100
        data = bytes([high * 16 + low, hundreds])
        return self.send_command([0x14, 0x01], data) is True
    
    def get_af_level(self) -> Optional[int]:
        """Get AF level (0-255)."""
        response = self.send_command([0x14, 0x01])
        if isinstance(response, bytearray) and len(response) >= 2:
            low = response[0] & 0x0F
            high = (response[0] >> 4) & 0x0F
            hundreds = response[1] & 0x0F
            return hundreds * 100 + high * 10 + low
        return None
    
    # ==================== Squelch ====================
    
    def get_squelch_status(self) -> Optional[bool]:
        """
        Get squelch status.
        Returns: True if open, False if closed, None on error
        """
        response = self.send_command([0x15, 0x01])
        if isinstance(response, bytearray) and len(response) >= 1:
            return response[0] == 0x01
        return None
    
    # ==================== Noise Reduction ====================
    
    def set_noise_reduction(self, enabled: bool) -> bool:
        """Enable or disable noise reduction."""
        data = b"\x00\x01" if enabled else b"\x00\x00"
        return self.send_command([0x16, 0x40], data) is True
    
    def get_noise_reduction(self) -> Optional[bool]:
        """Get noise reduction status."""
        response = self.send_command([0x16, 0x40])
        if isinstance(response, bytearray) and len(response) >= 2:
            return response[1] == 0x01
        return None
    
    # ==================== Parameters (1A 05 category item) ====================
    
    def set_parameter(self, category: int, item: int, value: int) -> bool:
        """
        Set a parameter using 1A 05 command.
        Args:
            category: Parameter category
            item: Parameter item
            value: Parameter value (will be converted to BCD)
        """
        low = value % 10
        high = (value // 10) % 10
        hundreds = (value // 100) % 10
        thousands = (value // 1000) % 10
        data = bytes([high * 16 + low, thousands * 16 + hundreds])
        return self.send_command([0x1A, 0x05, category, item], data) is True
    
    def get_parameter(self, category: int, item: int) -> Optional[int]:
        """
        Get a parameter using 1A 05 command.
        Returns: Parameter value as integer
        """
        response = self.send_command([0x1A, 0x05, category, item])
        if isinstance(response, bytearray) and len(response) >= 2:
            low = response[0] & 0x0F
            high = (response[0] >> 4) & 0x0F
            hundreds = response[1] & 0x0F
            thousands = (response[1] >> 4) & 0x0F
            return thousands * 1000 + hundreds * 100 + high * 10 + low
        return None
    
    # ==================== ALE Settings ====================
    
    def set_lqa_decay(self, days: int) -> bool:
        """Set LQA Decay (0=disable, 1-30=days)."""
        return self.set_parameter(0x00, 0x00, days)
    
    def get_lqa_decay(self) -> Optional[int]:
        """Get LQA Decay setting."""
        return self.get_parameter(0x00, 0x00)
    
    def set_ber_threshold(self, level: int) -> bool:
        """Set BER Threshold level (0-48)."""
        return self.set_parameter(0x00, 0x01, level)
    
    def get_ber_threshold(self) -> Optional[int]:
        """Get BER Threshold level."""
        return self.get_parameter(0x00, 0x01)
    
    def set_golay_threshold(self, level: int) -> bool:
        """Set Golay Threshold level (0-3 = 1-3)."""
        return self.set_parameter(0x00, 0x02, level)
    
    def get_golay_threshold(self) -> Optional[int]:
        """Get Golay Threshold level."""
        return self.get_parameter(0x00, 0x02)
    
    def set_error_threshold(self, level: int) -> bool:
        """Set Error Threshold level (0-4)."""
        return self.set_parameter(0x00, 0x03, level)
    
    def get_error_threshold(self) -> Optional[int]:
        """Get Error Threshold level."""
        return self.get_parameter(0x00, 0x03)
    
    def set_silent(self, enabled: bool) -> bool:
        """Set Silent setting."""
        return self.set_parameter(0x00, 0x04, 1 if enabled else 0)
    
    def get_silent(self) -> Optional[bool]:
        """Get Silent setting."""
        value = self.get_parameter(0x00, 0x04)
        return value == 1 if value is not None else None
    
    def set_call_retry(self, count: int) -> bool:
        """Set Call Retry (0=off, 1-10)."""
        return self.set_parameter(0x00, 0x05, count)
    
    def get_call_retry(self) -> Optional[int]:
        """Get Call Retry setting."""
        return self.get_parameter(0x00, 0x05)
    
    def set_lqa_average(self, value: int) -> bool:
        """Set LQA Average (1-8)."""
        return self.set_parameter(0x00, 0x06, value)
    
    def get_lqa_average(self) -> Optional[int]:
        """Get LQA Average setting."""
        return self.get_parameter(0x00, 0x06)
    
    def set_lqa_request(self, enabled: bool) -> bool:
        """Set LQA Request."""
        return self.set_parameter(0x00, 0x07, 1 if enabled else 0)
    
    def get_lqa_request(self) -> Optional[bool]:
        """Get LQA Request setting."""
        value = self.get_parameter(0x00, 0x07)
        return value == 1 if value is not None else None
    
    # ==================== Audio Settings ====================
    
    def set_beep_level(self, level: int) -> bool:
        """Set Beep Level (0=off, 1-50)."""
        return self.set_parameter(0x01, 0x00, level)
    
    def get_beep_level(self) -> Optional[int]:
        """Get Beep Level."""
        return self.get_parameter(0x01, 0x00)
    
    def set_ringtone_level(self, level: int) -> bool:
        """Set Ringtone Level (0=off, 1-50)."""
        return self.set_parameter(0x01, 0x01, level)
    
    def get_ringtone_level(self) -> Optional[int]:
        """Get Ringtone Level."""
        return self.get_parameter(0x01, 0x01)
    
    def set_cw_sidetone_level(self, level: int) -> bool:
        """Set CW Side Tone Level (0=off, 1-50)."""
        return self.set_parameter(0x01, 0x02, level)
    
    def get_cw_sidetone_level(self) -> Optional[int]:
        """Get CW Side Tone Level."""
        return self.get_parameter(0x01, 0x02)
    
    # ==================== Call Settings ====================
    
    def set_accept_icom_selcall(self, enabled: bool) -> bool:
        """Set Accept Icom Selcall (permanently ON)."""
        return self.set_parameter(0x02, 0x00, 1 if enabled else 0)
    
    def set_accept_open_selcall(self, enabled: bool) -> bool:
        """Set Accept Open Selcall (permanently ON)."""
        return self.set_parameter(0x02, 0x01, 1 if enabled else 0)
    
    def set_accept_ale(self, enabled: bool) -> bool:
        """Set Accept ALE (permanently ON)."""
        return self.set_parameter(0x02, 0x02, 1 if enabled else 0)
    
    def set_accept_rfds(self, enabled: bool) -> bool:
        """Set Accept RFDS."""
        return self.set_parameter(0x02, 0x03, 1 if enabled else 0)
    
    def set_tx_open_stun_call(self, enabled: bool) -> bool:
        """Set TX Open STUN Call."""
        return self.set_parameter(0x02, 0x04, 1 if enabled else 0)
    
    def set_rx_timeout(self, seconds: int) -> bool:
        """Set RX Timeout timer (2-60 seconds)."""
        return self.set_parameter(0x02, 0x05, seconds)
    
    def get_rx_timeout(self) -> Optional[int]:
        """Get RX Timeout timer."""
        return self.get_parameter(0x02, 0x05)
    
    # ==================== Receiver Settings ====================
    
    def set_meter_squelch_level(self, level: int) -> bool:
        """Set Meter Squelch Level (0-50)."""
        return self.set_parameter(0x03, 0x00, level)
    
    def get_meter_squelch_level(self) -> Optional[int]:
        """Get Meter Squelch Level."""
        return self.get_parameter(0x03, 0x00)
    
    def set_noise_blanker(self, enabled: bool) -> bool:
        """Set Noise Blanker on/off."""
        return self.set_parameter(0x03, 0x01, 1 if enabled else 0)
    
    def get_noise_blanker(self) -> Optional[bool]:
        """Get Noise Blanker status."""
        value = self.get_parameter(0x03, 0x01)
        return value == 1 if value is not None else None
    
    def set_noise_blanker_level(self, level: int) -> bool:
        """Set Noise Blanker Level (0-15)."""
        return self.set_parameter(0x03, 0x02, level)
    
    def get_noise_blanker_level(self) -> Optional[int]:
        """Get Noise Blanker Level."""
        return self.get_parameter(0x03, 0x02)
    
    def set_noise_blanker_depth(self, depth: int) -> bool:
        """Set Noise Blanker Depth (0-9)."""
        return self.set_parameter(0x03, 0x03, depth)
    
    def get_noise_blanker_depth(self) -> Optional[int]:
        """Get Noise Blanker Depth."""
        return self.get_parameter(0x03, 0x03)
    
    def set_auto_notch(self, enabled: bool) -> bool:
        """Set Auto Notch."""
        return self.set_parameter(0x03, 0x04, 1 if enabled else 0)
    
    def get_auto_notch(self) -> Optional[bool]:
        """Get Auto Notch status."""
        value = self.get_parameter(0x03, 0x04)
        return value == 1 if value is not None else None
    
    def set_preamp(self, enabled: bool) -> bool:
        """Set Preamp on/off."""
        return self.set_parameter(0x03, 0x05, 1 if enabled else 0)
    
    def get_preamp(self) -> Optional[bool]:
        """Get Preamp status."""
        value = self.get_parameter(0x03, 0x05)
        return value == 1 if value is not None else None
    
    def set_agc(self, mode: int) -> bool:
        """Set AGC mode (0=Fast, 1=Mid, 2=Slow)."""
        return self.set_parameter(0x03, 0x06, mode)
    
    def get_agc(self) -> Optional[int]:
        """Get AGC mode."""
        return self.get_parameter(0x03, 0x06)
    
    def set_tx_power(self, watts: int) -> bool:
        """Set TX Power (5-125 watts)."""
        return self.set_parameter(0x03, 0x07, watts)
    
    def get_tx_power(self) -> Optional[int]:
        """Get TX Power."""
        return self.get_parameter(0x03, 0x07)
    
    def set_fan_mode(self, mode: int) -> bool:
        """Set Fan mode (0=Auto, 1=Low, 2=High)."""
        return self.set_parameter(0x03, 0x08, mode)
    
    def get_fan_mode(self) -> Optional[int]:
        """Get Fan mode."""
        return self.get_parameter(0x03, 0x08)
    
    # ==================== Speech Processor ====================
    
    def set_speech_processor(self, enabled: bool) -> bool:
        """Set Speech Processor on/off."""
        return self.set_parameter(0x03, 0x16, 1 if enabled else 0)
    
    def get_speech_processor(self) -> Optional[bool]:
        """Get Speech Processor status."""
        value = self.get_parameter(0x03, 0x16)
        return value == 1 if value is not None else None
    
    def set_speech_processor_level(self, level: int) -> bool:
        """Set Speech Processor Level (0-10)."""
        return self.set_parameter(0x03, 0x17, level)
    
    def get_speech_processor_level(self) -> Optional[int]:
        """Get Speech Processor Level."""
        return self.get_parameter(0x03, 0x17)
    
    # ==================== Tuner ====================
    
    def set_tuner(self, enabled: bool) -> bool:
        """Set Tuner on/off."""
        return self.set_parameter(0x03, 0x14, 1 if enabled else 0)
    
    def get_tuner(self) -> Optional[bool]:
        """Get Tuner status."""
        value = self.get_parameter(0x03, 0x14)
        return value == 1 if value is not None else None
    
    def set_ptt_tune(self, enabled: bool) -> bool:
        """Set PTT Tune."""
        return self.set_parameter(0x03, 0x15, 1 if enabled else 0)
    
    def get_ptt_tune(self) -> Optional[bool]:
        """Get PTT Tune status."""
        value = self.get_parameter(0x03, 0x15)
        return value == 1 if value is not None else None
    
    # ==================== USB Audio ====================
    
    def set_usb_audio_enabled(self, enabled: bool) -> bool:
        """Set USB Audio enabled."""
        return self.set_parameter(0x08, 0x00, 1 if enabled else 0)
    
    def get_usb_audio_enabled(self) -> Optional[bool]:
        """Get USB Audio enabled status."""
        value = self.get_parameter(0x08, 0x00)
        return value == 1 if value is not None else None
    
    def set_usb_filter(self, filter_type: int) -> bool:
        """Set USB Filter type."""
        return self.set_parameter(0x08, 0x02, filter_type)
    
    def get_usb_filter(self) -> Optional[int]:
        """Get USB Filter type."""
        return self.get_parameter(0x08, 0x02)
    
    def set_usb_source(self, source: int) -> bool:
        """Set USB Source."""
        return self.set_parameter(0x08, 0x03, source)
    
    def get_usb_source(self) -> Optional[int]:
        """Get USB Source."""
        return self.get_parameter(0x08, 0x03)


# Example usage
if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python f8101_command_impl.py <port>")
        print("Example: python f8101_command_impl.py COM6")
        sys.exit(1)
    
    port = sys.argv[1]
    
    try:
        with F8101Extended(port) as radio:
            print("\n=== Testing Extended Commands ===\n")
            
            # Test frequency
            freq = radio.get_frequency()
            if freq:
                print(f"Current frequency: {freq/1e6:.3f} MHz")
            
            # Test noise blanker
            nb_status = radio.get_noise_blanker()
            if nb_status is not None:
                print(f"Noise Blanker: {'ON' if nb_status else 'OFF'}")
            
            # Test preamp
            preamp = radio.get_preamp()
            if preamp is not None:
                print(f"Preamp: {'ON' if preamp else 'OFF'}")
            
            # Test AGC
            agc = radio.get_agc()
            if agc is not None:
                agc_modes = {0: "Fast", 1: "Mid", 2: "Slow"}
                print(f"AGC: {agc_modes.get(agc, 'Unknown')}")
            
            # Test TX power
            power = radio.get_tx_power()
            if power is not None:
                print(f"TX Power: {power} watts")
            
            print("\n=== Test Complete ===")
    
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
