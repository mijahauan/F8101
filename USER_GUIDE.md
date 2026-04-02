# F8101 Radio Control - User Guide

## Table of Contents

1. [Getting Started](#getting-started)
2. [First Time Setup](#first-time-setup)
3. [Main Interface](#main-interface)
4. [Common Operations](#common-operations)
5. [Advanced Features](#advanced-features)
6. [Troubleshooting](#troubleshooting)
7. [Tips and Best Practices](#tips-and-best-practices)

## Getting Started

### Prerequisites

Before using the F8101 Control application, ensure you have:

1. **Icom F8101 HF Transceiver**
2. **USB Cable** (typically USB-A to USB-B)
3. **Computer** running Windows, Linux, or macOS
4. **Python 3.11 or higher** installed
5. **USB-to-Serial Drivers** (usually installed automatically)

### Installation

#### Option 1: Quick Install (Recommended)

```bash
# Clone the repository
git clone https://github.com/mijahauan/F8101.git
cd F8101

# Install dependencies
pip install -r requirements.txt

# Run the application
python f8101_gui_enhanced.py
```

#### Option 2: Full Install

```bash
# Clone and install as a package
git clone https://github.com/mijahauan/F8101.git
cd F8101
pip install -e .

# Run from anywhere
f8101-gui
```

## First Time Setup

### Step 1: Connect Your Radio

1. Power off the F8101 radio
2. Connect the USB cable between your computer and the radio
3. Power on the radio
4. Wait for your operating system to recognize the device

**Windows**: Check Device Manager → Ports (COM & LPT) for the COM port number

**Linux**: Check `/dev/ttyUSB*` or `/dev/ttyACM*`

**macOS**: Check `/dev/cu.usbserial*` or `/dev/tty.usbserial*`

### Step 2: Configure CI-V Settings on Radio

The F8101 must be configured for CI-V communication:

1. Enter the radio's menu system
2. Navigate to CI-V settings
3. Verify or set:
   - **CI-V Address**: 0x8A (default)
   - **CI-V Baud Rate**: 38400
   - **CI-V Transceive**: OFF (recommended)

Refer to your F8101 manual for exact menu navigation steps.

### Step 3: Launch the Application

1. Run `python f8101_gui_enhanced.py`
2. The **Port Selection Dialog** will appear
3. Select your serial port from the dropdown
4. Verify the CI-V address (default: 0x8A)
5. Click **Connect**

If successful, you'll see "Connected to [port]" in the status bar.

## Main Interface

The F8101 Control GUI is organized into several functional areas:

### Configuration Frame

Located in the upper portion of the window, this frame contains:

- **Noise Blanker Controls**
  - Toggle switch (ON/OFF)
  - Level slider (0-15)
  - Depth slider (0-9)

- **Squelch Control**
  - Level slider (0-50)

- **Audio Controls**
  - Volume slider (0-100%)
  - Mute checkbox

- **Speech Processor**
  - Toggle switch (ON/OFF)
  - Level slider (0-10)

### Frequency Display

- **VFO A Label**: Shows current operating frequency
- **VFO B Label**: Shows sub-receiver frequency (if applicable)

### Status Bar

Located at the bottom of the window:
- Connection status
- Current frequency
- Error messages
- Operation feedback

## Common Operations

### Changing Frequency

**Method 1: Direct Entry** (if implemented in UI)
1. Click on the frequency display
2. Enter the desired frequency in MHz
3. Press Enter

**Method 2: Command Line**
```bash
python f8101_radio.py COM6 --freq 14.250
```

### Adjusting Audio Volume

1. Locate the **Audio Volume** slider
2. Move the slider left (quieter) or right (louder)
3. Changes are applied immediately

**Quick Mute**: Check the **Mute** checkbox

### Enabling Noise Blanker

The Noise Blanker helps reduce impulse noise:

1. Check the **Noise Blanker** toggle
2. Adjust **Level** slider (start at 7-8)
3. Adjust **Depth** slider (start at 4-5)
4. Fine-tune based on noise conditions

**Tip**: Too much noise blanker can reduce signal quality. Use the minimum effective settings.

### Adjusting Squelch

Squelch mutes the receiver when no signal is present:

1. Move the **Squelch** slider to the right
2. Stop when background noise just disappears
3. Signals should now break squelch

**Tip**: Set squelch just above the noise floor for best results.

### Using Speech Processor

The speech processor increases average transmit power:

1. Check the **Speech Processor** toggle
2. Set **Level** slider (start at 5)
3. Monitor your transmitted audio quality
4. Adjust level as needed

**Warning**: Excessive speech processing can cause distortion.

### Auto Tune

To automatically tune the antenna tuner:

1. Ensure you're on a frequency that needs tuning
2. Click the **Auto Tune** button
3. Wait for the tuning process to complete (5-30 seconds)
4. Check the status bar for confirmation

## Advanced Features

### Command Queue System

The application uses a command queue to ensure reliable operation:

- Commands are executed sequentially
- No CI-V bus collisions
- Automatic retry on failure (where appropriate)

**What this means for you**: 
- You can click multiple controls quickly
- The application will execute them in order
- No need to wait between operations

### Automatic Status Polling

The application automatically polls the radio every second for:

- Current frequency
- S-meter reading
- Power meter reading
- Other status indicators

This keeps the display synchronized with the radio.

### Settings Persistence

The application remembers:

- Last used serial port
- Last used CI-V address
- Window size and position
- Control positions (planned feature)

Settings are stored in:
- **Windows**: Registry
- **Linux**: `~/.config/F8101Control/`
- **macOS**: `~/Library/Preferences/`

## Troubleshooting

### Problem: "No ports found"

**Solutions**:
1. Verify USB cable is connected
2. Check radio is powered on
3. Install USB-to-serial drivers:
   - Windows: Usually automatic, or download from manufacturer
   - Linux: Usually built-in (check `dmesg` after plugging in)
   - macOS: May require driver installation

4. Click **Refresh** in the port selection dialog

### Problem: "Connection Error" or "Timeout"

**Solutions**:
1. Verify CI-V address matches radio settings (default: 0x8A)
2. Check baud rate on radio is 38400
3. Ensure no other application is using the serial port
4. Try a different USB port
5. Try a different USB cable
6. Restart the radio

### Problem: Commands don't work

**Solutions**:
1. Some commands require specific radio modes
2. Check if radio is in MGR (Manager) mode for advanced settings
3. Consult F8101 manual for mode requirements
4. Check status bar for error messages

### Problem: Application freezes

**Solutions**:
1. This should not happen due to threading, but if it does:
2. Close and restart the application
3. Check for error messages in the console
4. Report the issue on GitHub with steps to reproduce

### Problem: Incorrect frequency display

**Solutions**:
1. This may indicate BCD encoding/decoding issues
2. Try setting a known frequency manually
3. Power cycle the radio
4. Report the issue with the frequency value shown

## Tips and Best Practices

### General Usage

1. **Start with defaults**: Don't adjust too many settings at once
2. **Monitor status bar**: It provides real-time feedback
3. **Use appropriate modes**: Some features require specific radio modes
4. **Save configurations**: Note settings that work well for your station

### Noise Reduction

1. **Noise Blanker**: Best for impulse noise (power lines, motors)
   - Start with Level: 7, Depth: 5
   - Adjust based on noise type

2. **Noise Reduction**: Best for continuous noise
   - Try enabling if Noise Blanker isn't effective
   - May affect signal quality on weak signals

3. **Combination**: You can use both together, but monitor signal quality

### Audio Settings

1. **Volume**: Set radio volume to comfortable level
2. **Speech Processor**: Use moderately (level 4-6) for normal operation
3. **Beep/Ringtone**: Adjust to preference (not too loud)

### Transmit Settings

1. **TX Power**: Start with lower power and increase as needed
2. **Speech Processor**: Monitor your transmitted audio quality
3. **Tuner**: Run auto-tune when changing frequency significantly

### Performance

1. **Polling Interval**: Default 1 second is good for most uses
2. **Command Queue**: Don't worry about clicking too fast
3. **Thread Safety**: All operations are thread-safe

### Maintenance

1. **Keep software updated**: Check GitHub for updates
2. **Backup settings**: Note your preferred configurations
3. **Report issues**: Help improve the software by reporting bugs

## Keyboard Shortcuts

(To be implemented in future versions)

- `Ctrl+Q`: Quit application
- `Ctrl+R`: Reconnect to radio
- `Ctrl+F`: Focus frequency entry
- `M`: Toggle mute
- `Space`: PTT (if implemented)

## Command Line Interface

For automation or scripting, use the CLI:

```bash
# Get radio information
python f8101_radio.py COM6 --info

# Set frequency
python f8101_radio.py COM6 --freq 14.250

# Test extended commands
python f8101_command_impl.py COM6
```

## Further Reading

- **F8101 Manual**: Complete radio operation guide
- **CI-V Protocol**: Technical details of the communication protocol
- **README.md**: Technical documentation and architecture
- **F8101commands.csv**: Complete command reference

## Getting Help

1. **Check this guide** for common issues
2. **Consult the README.md** for technical details
3. **Review F8101 manual** for radio-specific questions
4. **Open an issue on GitHub** for bugs or feature requests
5. **Check existing issues** for similar problems

## Contributing

If you'd like to contribute:

1. Fork the repository
2. Make your improvements
3. Test thoroughly
4. Submit a pull request

Contributions welcome for:
- Additional features
- Bug fixes
- Documentation improvements
- UI enhancements
- Testing and validation

---

**Version**: 1.0.0  
**Last Updated**: February 2026  
**Project**: https://github.com/mijahauan/F8101
