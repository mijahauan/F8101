"""
F8101 Command Manager

Loads and manages CI-V commands from F8101commands.csv
Provides a structured interface to all radio commands.

Author: F8101 Control Project
License: See LICENSE file
"""

import csv
import os
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass


@dataclass
class RadioCommand:
    """Represents a single CI-V command for the F8101."""
    cmd: str
    subcmd: str = ""
    category: str = ""
    item: str = ""
    data_range: str = ""
    description: str = ""
    
    def get_command_bytes(self) -> List[int]:
        """Convert command string to list of integers."""
        result = []
        if self.cmd:
            result.append(int(self.cmd, 16))
        if self.subcmd:
            result.append(int(self.subcmd, 16))
        if self.category:
            result.append(int(self.category, 16))
        if self.item:
            result.append(int(self.item, 16))
        return result
    
    def __str__(self):
        """String representation for debugging."""
        cmd_str = " ".join([self.cmd, self.subcmd, self.category, self.item]).strip()
        return f"[{cmd_str}] {self.description}"


class F8101CommandManager:
    """
    Manages F8101 CI-V commands loaded from CSV file.
    Provides convenient access to commands by function.
    """
    
    def __init__(self, csv_path: Optional[str] = None):
        """
        Initialize command manager.
        
        Args:
            csv_path: Path to F8101commands.csv (defaults to same directory)
        """
        if csv_path is None:
            csv_path = os.path.join(os.path.dirname(__file__), "F8101commands.csv")
        
        self.csv_path = csv_path
        self.commands: List[RadioCommand] = []
        self.command_map: Dict[str, RadioCommand] = {}
        
        self.load_commands()
    
    def load_commands(self):
        """Load commands from CSV file."""
        if not os.path.exists(self.csv_path):
            raise FileNotFoundError(f"Command CSV not found: {self.csv_path}")
        
        with open(self.csv_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            next(reader)  # Skip header row
            
            for row in reader:
                if len(row) < 6:
                    continue  # Skip incomplete rows
                
                cmd = RadioCommand(
                    cmd=row[0].strip(),
                    subcmd=row[1].strip() if len(row) > 1 else "",
                    category=row[2].strip() if len(row) > 2 else "",
                    item=row[3].strip() if len(row) > 3 else "",
                    data_range=row[4].strip() if len(row) > 4 else "",
                    description=row[5].strip() if len(row) > 5 else ""
                )
                
                self.commands.append(cmd)
                
                # Create lookup key
                key = self._make_key(cmd.cmd, cmd.subcmd, cmd.category, cmd.item)
                self.command_map[key] = cmd
    
    def _make_key(self, cmd: str, subcmd: str = "", category: str = "", item: str = "") -> str:
        """Create a lookup key from command components."""
        return f"{cmd}:{subcmd}:{category}:{item}".upper()
    
    def get_command(self, cmd: str, subcmd: str = "", category: str = "", item: str = "") -> Optional[RadioCommand]:
        """
        Get a command by its components.
        
        Args:
            cmd: Main command byte (hex string, e.g., "1A")
            subcmd: Subcommand byte (optional)
            category: Category byte (optional)
            item: Item byte (optional)
        
        Returns:
            RadioCommand if found, None otherwise
        """
        key = self._make_key(cmd, subcmd, category, item)
        return self.command_map.get(key)
    
    def search_commands(self, keyword: str) -> List[RadioCommand]:
        """
        Search for commands by keyword in description.
        
        Args:
            keyword: Search term (case-insensitive)
        
        Returns:
            List of matching commands
        """
        keyword = keyword.lower()
        return [cmd for cmd in self.commands if keyword in cmd.description.lower()]
    
    def get_all_commands(self) -> List[RadioCommand]:
        """Get all loaded commands."""
        return self.commands.copy()
    
    # Convenience methods for common command categories
    
    def get_frequency_commands(self) -> List[RadioCommand]:
        """Get all frequency-related commands."""
        return [cmd for cmd in self.commands if 'freq' in cmd.description.lower()]
    
    def get_parameter_commands(self) -> List[RadioCommand]:
        """Get all parameter commands (1A 05 category item)."""
        return [cmd for cmd in self.commands if cmd.cmd == "1A" and cmd.subcmd == "05"]
    
    def get_meter_commands(self) -> List[RadioCommand]:
        """Get all meter reading commands."""
        return [cmd for cmd in self.commands if cmd.cmd == "15"]


# Predefined command constants for common operations
class Commands:
    """Common F8101 commands as constants."""
    
    # Frequency
    READ_FREQ = [0x03]
    SET_FREQ = [0x1A, 0x35]
    READ_FREQ_RANGE = [0x02]
    
    # VFO
    SELECT_VFO_A = [0x07, 0x00]
    SELECT_VFO_B = [0x07, 0x01]
    
    # Memory
    SELECT_MEMORY = [0x08]
    
    # Scan
    SCAN_STOP = [0x0E, 0x00]
    SCAN_START = [0x0E, 0x01]
    
    # Audio
    AF_LEVEL = [0x14, 0x01]
    
    # Meters
    SQUELCH_STATUS = [0x15, 0x01]
    S_METER = [0x15, 0x02]
    POWER_METER = [0x15, 0x11]
    
    # Noise Reduction
    NR_OFF = [0x16, 0x40, 0x00]
    NR_ON = [0x16, 0x40, 0x01]
    
    # PTT
    PTT_STATUS = [0x1C, 0x00]
    
    # TX/RX Mode
    TX_RX_MODE = [0x1A, 0x34]
    TX_STATUS = [0x1A, 0x37]
    
    # Tuner
    TUNER_STATUS = [0x1C, 0x01]


# Example usage and testing
if __name__ == '__main__':
    manager = F8101CommandManager()
    
    print(f"Loaded {len(manager.commands)} commands\n")
    
    # Search examples
    print("=== Frequency Commands ===")
    for cmd in manager.get_frequency_commands()[:5]:
        print(f"  {cmd}")
    
    print("\n=== Noise Commands ===")
    for cmd in manager.search_commands("noise")[:5]:
        print(f"  {cmd}")
    
    print("\n=== Parameter Commands (first 10) ===")
    for cmd in manager.get_parameter_commands()[:10]:
        print(f"  {cmd}")
    
    # Get specific command
    print("\n=== Specific Command Lookup ===")
    cmd = manager.get_command("1A", "05", "03", "01")
    if cmd:
        print(f"  Found: {cmd}")
        print(f"  Bytes: {[hex(b) for b in cmd.get_command_bytes()]}")
