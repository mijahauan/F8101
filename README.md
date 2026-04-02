# Icom F8101 Radio Control Application

A comprehensive Python GUI application for controlling the Icom F8101 HF transceiver via the CI-V (Computer Interface V) protocol over USB/serial connection.

## Features

- **Full Radio Control**: Frequency, VFO, memory, scan, and all major radio functions
- **Comprehensive Settings**: Access to 50+ radio parameters including:
  - Noise Blanker (with level and depth control)
  - Noise Reduction
  - Speech Processor
  - AGC modes
  - Preamp
  - Tuner control
  - TX Power
  - Audio levels (AF, beep, ringtone, CW sidetone)
  - ALE settings (LQA, BER, Golay thresholds, etc.)
  - And many more...
- **Real-time Monitoring**: Automatic polling of frequency, S-meter, and power meter
- **Responsive GUI**: Threaded architecture keeps interface responsive during radio communication
- **Settings Persistence**: Remembers your last port, window size, and preferences
- **Cross-platform**: Works on Windows, Linux, and macOS

## Requirements

- Python 3.11 or higher
- PySide6 (Qt for Python)
- pyserial
- Icom F8101 radio with USB or serial connection

## Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/mijahauan/F8101.git
   cd F8101
   ```

2. **Install dependencies**:
   ```bash
   pip install PySide6 pyserial
   ```

3. **Connect your radio**:
   - Connect the F8101 to your computer via USB
   - Install any necessary USB-to-serial drivers
   - Note the serial port name (e.g., `COM6` on Windows, `/dev/ttyUSB0` on Linux)

## Usage

### GUI Application

Run the main GUI application:

```bash
python f8101_gui_enhanced.py
```

On first launch, you'll be prompted to select your serial port and CI-V address (default: 0x8A).

### Command Line Testing

Test basic radio communication:

```bash
# Print radio information
python f8101_radio.py COM6 --info

# Set frequency to 14.250 MHz
python f8101_radio.py COM6 --freq 14.250
```

Test extended commands:

```bash
python f8101_command_impl.py COM6
```

### Command Manager

Explore available commands:

```bash
python f8101_commands.py
```

## Project Structure

```
F8101/
├── f8101_radio.py           # Core CI-V communication class
├── f8101_command_impl.py    # Extended command implementations
├── f8101_commands.py         # Command manager (loads from CSV)
├── f8101_gui_enhanced.py    # Main GUI application
├── f8101serial.py           # Serial port utilities
├── F8101commands.csv        # Complete command reference (136 commands)
├── F8101.ui                 # Qt Designer UI file
├── F8101.ui.notes           # UI design notes
├── IcomF8101.py            # Original implementation (legacy)
├── f8101.py                # Original implementation (legacy)
└── README.md               # This file
```

## Architecture

### Core Components

1. **f8101_radio.py**: Low-level CI-V protocol implementation
   - Frame construction and parsing
   - BCD encoding/decoding for frequencies
   - Basic radio commands (frequency, PTT, meters)
   - Context manager support for safe resource handling

2. **f8101_command_impl.py**: High-level command interface
   - Extends F8101Radio with user-friendly methods
   - Implements 50+ commands from the CSV reference
   - Type-safe parameter handling
   - Descriptive method names

3. **f8101_commands.py**: Command database manager
   - Loads all 136 commands from CSV
   - Provides search and lookup functionality
   - Command categorization

4. **f8101_gui_enhanced.py**: GUI application
   - PySide6-based interface
   - Threaded radio communication (RadioWorker)
   - Command queue for reliable operation
   - Automatic status polling
   - Settings persistence

### Threading Model

The application uses a worker thread pattern:

- **Main Thread**: Handles all GUI updates and user interactions
- **RadioWorker Thread**: Handles all serial communication
- **Communication**: Qt signals and slots for thread-safe messaging

This ensures the GUI remains responsive even during long radio operations.

### Command Queue

Commands are queued and executed sequentially to avoid:
- CI-V bus collisions
- Radio buffer overflows
- Response parsing errors

## CI-V Protocol

The F8101 uses Icom's CI-V protocol with these settings:

- **Baud Rate**: 38400
- **Data Bits**: 8
- **Parity**: None
- **Stop Bits**: 1
- **Default Address**: 0x8A
- **Controller Address**: 0xE0

### Frame Format

```
FE FE [Radio] [Controller] [Command] [Data...] FD
```

Example - Read frequency:
```
FE FE 8A E0 03 FD
```

Response:
```
FE FE E0 8A 03 [5 bytes BCD freq] FD
```

## Troubleshooting

### Connection Issues

1. **Port not found**:
   - Verify USB cable is connected
   - Check Device Manager (Windows) or `ls /dev/tty*` (Linux)
   - Install USB-to-serial drivers if needed

2. **Timeout errors**:
   - Verify radio is powered on
   - Check CI-V address matches radio settings
   - Try a different USB port or cable

3. **Permission denied (Linux)**:
   ```bash
   sudo usermod -a -G dialout $USER
   # Log out and back in
   ```

### Command Failures

- Some commands require the radio to be in specific modes (e.g., MGR mode)
- Check the F8101 manual for mode requirements
- Verify command parameters are within valid ranges

## Development

### Adding New Commands

1. Add command to `F8101commands.csv` if not present
2. Implement method in `f8101_command_impl.py`:
   ```python
   def set_my_parameter(self, value: int) -> bool:
       """Set my parameter description."""
       return self.set_parameter(0xCAT, 0xITEM, value)
   ```
3. Add GUI widget connection in `f8101_gui_enhanced.py`

### Testing Without Radio

You can test the GUI without a connected radio by modifying the connection dialog to skip actual serial port opening. The command queue and threading architecture will still function.

## References

- [Icom F8101 Manual](https://www.dnd.hu/uploads/termek_doc/Icom_IC-F8101_manual_en.pdf)
- [CI-V Reference Manual](https://www.cryptomuseum.com/ref/protocol/civ/)
- [CI-V Command Structure](https://plicht.de/ci-v/)

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

See LICENSE file for details.

## Acknowledgments

- Original code fragments by mijahauan
- CI-V protocol documentation by Icom
- PySide6 framework by The Qt Company

## Support

For issues and questions:
- Open an issue on GitHub
- Check the F8101 manual for radio-specific questions
- Consult the CI-V protocol documentation for low-level details
