# Quick Start Guide - F8101 Radio Control

## Installation (5 minutes)

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- PySide6 (Qt GUI framework)
- pyserial (Serial communication)

### 2. Connect Your Radio

1. Connect F8101 to computer via USB cable
2. Power on the radio
3. Note the serial port:
   - **Windows**: Check Device Manager → COM6, COM7, etc.
   - **Linux**: Usually `/dev/ttyUSB0` or `/dev/ttyUSB1`
   - **macOS**: Usually `/dev/cu.usbserial-*`

### 3. Launch the Application

```bash
python f8101_gui_enhanced.py
```

### 4. Select Port and Connect

1. Choose your serial port from dropdown
2. Verify CI-V address is 0x8A (default)
3. Click **Connect**

## First Test

Once connected, you should see:
- Current frequency in status bar
- "Connected to [port]" message
- GUI controls become active

### Try These Controls:

1. **Volume Slider**: Adjust audio level
2. **Squelch Slider**: Set squelch threshold
3. **Noise Blanker**: Toggle on/off and adjust level
4. **Mute Checkbox**: Quick mute

## Common Issues

### "No ports found"
- Check USB cable connection
- Verify radio is powered on
- Try different USB port
- Install USB-to-serial drivers

### "Connection Error"
- Verify CI-V address (should be 0x8A)
- Check radio CI-V settings (baud: 38400)
- Close other programs using the port
- Try restarting the radio

### Linux Permission Denied
```bash
sudo usermod -a -G dialout $USER
# Log out and back in
```

## Command Line Testing

Test without GUI:

```bash
# Show radio info
python f8101_radio.py COM6 --info

# Set frequency to 14.250 MHz
python f8101_radio.py COM6 --freq 14.250
```

## Next Steps

1. Read **USER_GUIDE.md** for detailed instructions
2. Read **README.md** for technical details
3. Explore the GUI controls
4. Report issues on GitHub

## File Reference

- **f8101_gui_enhanced.py**: Main GUI application
- **f8101_radio.py**: Core radio control library
- **f8101_command_impl.py**: Extended command library
- **F8101commands.csv**: Complete command reference

## Getting Help

- **USER_GUIDE.md**: Comprehensive user documentation
- **README.md**: Technical documentation
- **GitHub Issues**: Report bugs or request features

---

**Quick Start Version**: 1.0  
**Project**: https://github.com/mijahauan/F8101
