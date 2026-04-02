"""
Icom F8101 Radio Control GUI Application - Enhanced Version

This application provides a comprehensive graphical interface to control
the Icom F8101 HF transceiver via the CI-V protocol.

Features:
- Threaded serial communication
- Automatic status polling
- Command queue for reliable operation
- Widget-to-command mapping
- Settings persistence

Author: F8101 Control Project
License: See LICENSE file
"""

import sys
import os
import queue
from typing import Optional, Any
from enum import Enum

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QMessageBox, QDialog,
    QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QPushButton,
    QSlider, QCheckBox, QSpinBox
)
from PySide6.QtCore import QThread, Signal, Slot, QSettings, QTimer, Qt
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QFile, QIODevice
import serial
import serial.tools.list_ports

from f8101_radio import F8101Radio
from f8101_commands import F8101CommandManager, Commands


class CommandRequest:
    """Represents a command request in the queue."""
    def __init__(self, command: list, data: bytes = b"", callback=None):
        self.command = command
        self.data = data
        self.callback = callback


class RadioWorker(QThread):
    """
    Enhanced worker thread for radio communication.
    
    Features:
    - Command queue for sequential execution
    - Periodic status polling
    - Error recovery
    - Thread-safe signal/slot communication
    """
    
    # Signals for communicating with GUI thread
    connection_status = Signal(bool, str)  # success, message
    frequency_updated = Signal(int)  # frequency in Hz
    s_meter_updated = Signal(int)  # S-meter reading
    power_meter_updated = Signal(int)  # Power meter reading
    squelch_updated = Signal(int)  # Squelch level
    parameter_updated = Signal(str, int)  # parameter name, value
    error_occurred = Signal(str)  # error message
    command_completed = Signal(bool)  # success status
    
    def __init__(self, port_name: str, civ_address: int = 0x8A):
        super().__init__()
        self.port_name = port_name
        self.civ_address = civ_address
        self.radio: Optional[F8101Radio] = None
        self._running = True
        self._command_queue = queue.Queue()
        self._poll_interval = 1000  # Poll every 1 second
        self._poll_counter = 0
    
    def run(self):
        """Thread main loop - establishes connection and processes commands."""
        try:
            # Open connection to radio
            self.radio = F8101Radio(self.port_name, self.civ_address, auto_init=True)
            self.connection_status.emit(True, f"Connected to {self.port_name}")
            
            # Initial status read
            self.read_initial_status()
            
            # Main loop: process commands and poll status
            while self._running:
                # Process pending commands
                try:
                    cmd_request = self._command_queue.get(timeout=0.1)
                    self._execute_command(cmd_request)
                except queue.Empty:
                    pass
                
                # Periodic status polling
                self._poll_counter += 100
                if self._poll_counter >= self._poll_interval:
                    self._poll_counter = 0
                    self.poll_status()
                
                self.msleep(100)  # Sleep 100ms
        
        except serial.SerialException as e:
            self.connection_status.emit(False, f"Serial error: {e}")
        except Exception as e:
            self.connection_status.emit(False, f"Unexpected error: {e}")
        finally:
            if self.radio:
                self.radio.close()
    
    def _execute_command(self, cmd_request: CommandRequest):
        """Execute a command request."""
        if not self.radio:
            return
        
        try:
            response = self.radio.send_command(cmd_request.command, cmd_request.data)
            
            # Call callback if provided
            if cmd_request.callback:
                cmd_request.callback(response)
            
            # Emit completion signal
            self.command_completed.emit(response is not False)
            
        except Exception as e:
            self.error_occurred.emit(f"Command error: {e}")
            self.command_completed.emit(False)
    
    def queue_command(self, command: list, data: bytes = b"", callback=None):
        """Add a command to the execution queue."""
        self._command_queue.put(CommandRequest(command, data, callback))
    
    def read_initial_status(self):
        """Read initial radio status and emit signals."""
        if not self.radio:
            return
        
        try:
            # Read frequency
            freq = self.radio.get_frequency()
            if freq:
                self.frequency_updated.emit(freq)
            
            # Read meters
            s_meter = self.radio.get_s_meter()
            if s_meter is not None:
                self.s_meter_updated.emit(s_meter)
            
            power = self.radio.get_power_meter()
            if power is not None:
                self.power_meter_updated.emit(power)
            
        except Exception as e:
            self.error_occurred.emit(f"Error reading initial status: {e}")
    
    def poll_status(self):
        """Poll radio status periodically."""
        if not self.radio:
            return
        
        try:
            # Read frequency
            freq = self.radio.get_frequency()
            if freq:
                self.frequency_updated.emit(freq)
            
            # Read S-meter
            s_meter = self.radio.get_s_meter()
            if s_meter is not None:
                self.s_meter_updated.emit(s_meter)
            
            # Read power meter
            power = self.radio.get_power_meter()
            if power is not None:
                self.power_meter_updated.emit(power)
            
        except Exception as e:
            # Don't spam error messages for polling failures
            pass
    
    def stop(self):
        """Stop the worker thread."""
        self._running = False
        self.wait()
    
    # Command methods (called from GUI thread)
    
    @Slot(int)
    def set_frequency(self, hz: int):
        """Set radio frequency."""
        def callback(response):
            if response is True:
                # Read back to confirm
                actual = self.radio.get_frequency()
                if actual:
                    self.frequency_updated.emit(actual)
            else:
                self.error_occurred.emit("Failed to set frequency")
        
        freq_data = self.radio.encode_frequency(hz) if self.radio else b""
        self.queue_command(Commands.SET_FREQ, freq_data, callback)
    
    @Slot(bool)
    def set_ptt(self, transmit: bool):
        """Set PTT state."""
        data = b"\x01" if transmit else b"\x00"
        self.queue_command(Commands.PTT_STATUS, data)
    
    @Slot(int)
    def set_noise_blanker(self, enabled: int):
        """Set noise blanker on/off."""
        data = b"\x00\x01" if enabled else b"\x00\x00"
        self.queue_command([0x1A, 0x05, 0x03, 0x01], data)
    
    @Slot(int)
    def set_noise_reduction(self, enabled: int):
        """Set noise reduction on/off."""
        command = Commands.NR_ON if enabled else Commands.NR_OFF
        self.queue_command(command)
    
    @Slot(int)
    def set_squelch_level(self, level: int):
        """Set squelch level (0-50)."""
        # Convert to BCD format
        low = level % 10
        high = level // 10
        data = bytes([high * 16 + low, 0x00])
        self.queue_command([0x1A, 0x05, 0x03, 0x00], data)


class PortSelectionDialog(QDialog):
    """Dialog for selecting serial port and CI-V address."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select Radio Connection")
        self.setModal(True)
        self.resize(400, 150)
        
        layout = QVBoxLayout()
        
        # Port selection
        port_layout = QHBoxLayout()
        port_layout.addWidget(QLabel("Serial Port:"))
        self.port_combo = QComboBox()
        self.refresh_ports()
        port_layout.addWidget(self.port_combo)
        
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh_ports)
        port_layout.addWidget(refresh_btn)
        
        layout.addLayout(port_layout)
        
        # CI-V address selection
        addr_layout = QHBoxLayout()
        addr_layout.addWidget(QLabel("CI-V Address:"))
        self.addr_combo = QComboBox()
        self.addr_combo.addItem("0x8A (F8101 Default)", 0x8A)
        self.addr_combo.addItem("0x76 (IC-7300)", 0x76)
        self.addr_combo.addItem("0xA2 (IC-9700)", 0xA2)
        addr_layout.addWidget(self.addr_combo)
        layout.addLayout(addr_layout)
        
        # Buttons
        btn_layout = QHBoxLayout()
        connect_btn = QPushButton("Connect")
        connect_btn.setDefault(True)
        connect_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(connect_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)
    
    def refresh_ports(self):
        """Refresh the list of available serial ports."""
        self.port_combo.clear()
        ports = serial.tools.list_ports.comports()
        
        if not ports:
            self.port_combo.addItem("No ports found", None)
        else:
            for port in ports:
                # Show port name and description
                display = f"{port.device}"
                if port.description and port.description != port.device:
                    display += f" - {port.description}"
                self.port_combo.addItem(display, port.device)
    
    def get_selection(self):
        """Return selected port and address."""
        port = self.port_combo.currentData()
        addr = self.addr_combo.currentData()
        return port, addr


class F8101MainWindow(QMainWindow):
    """Main application window for F8101 control."""
    
    # Signals for thread-safe communication
    request_frequency_change = Signal(int)
    request_ptt_change = Signal(bool)
    request_nb_change = Signal(int)
    request_nr_change = Signal(int)
    request_squelch_change = Signal(int)
    
    def __init__(self):
        super().__init__()
        
        self.radio_worker: Optional[RadioWorker] = None
        self.settings = QSettings("F8101Control", "F8101GUI")
        self.command_manager = F8101CommandManager()
        
        # Load UI from .ui file
        self.load_ui()
        
        # Setup window
        self.setWindowTitle("Icom F8101 Control")
        
        # Restore window geometry
        geometry = self.settings.value("geometry")
        if geometry:
            self.restoreGeometry(geometry)
        
        # Connect to radio
        self.connect_to_radio()
    
    def load_ui(self):
        """Load the UI from F8101.ui file."""
        ui_file_path = os.path.join(os.path.dirname(__file__), "F8101.ui")
        
        if not os.path.exists(ui_file_path):
            QMessageBox.critical(
                self,
                "UI File Not Found",
                f"Could not find F8101.ui at {ui_file_path}"
            )
            sys.exit(1)
        
        # Load UI file
        ui_file = QFile(ui_file_path)
        if not ui_file.open(QIODevice.ReadOnly):
            QMessageBox.critical(
                self,
                "UI Load Error",
                f"Could not open UI file: {ui_file.errorString()}"
            )
            sys.exit(1)
        
        loader = QUiLoader()
        self.ui_widget = loader.load(ui_file, self)
        ui_file.close()
        
        if self.ui_widget is None:
            QMessageBox.critical(
                self,
                "UI Load Error",
                "Failed to load UI from F8101.ui"
            )
            sys.exit(1)
        
        # Set as central widget
        self.setCentralWidget(self.ui_widget)
        
        # Find and store references to important widgets
        self.find_widgets()
        
        # Connect UI signals to slots
        self.connect_ui_signals()
    
    def find_widgets(self):
        """Find and store references to UI widgets."""
        # Try to find common widgets (some may not exist in the UI)
        self.nb_toggle = self.ui_widget.findChild(QCheckBox, "noise_blanker_toggle")
        self.nb_level_slider = self.ui_widget.findChild(QSlider, "nb_level_slider")
        self.nb_depth_slider = self.ui_widget.findChild(QSlider, "nb_depth_slider")
        self.squelch_slider = self.ui_widget.findChild(QSlider, "squelch_slider")
        self.audio_volume = self.ui_widget.findChild(QSlider, "audio_volume")
        self.speech_proc_toggle = self.ui_widget.findChild(QCheckBox, "speech_processor_toggle")
        self.speech_proc_level = self.ui_widget.findChild(QSlider, "speech_proc_level_slider")
        self.auto_tun_button = self.ui_widget.findChild(QPushButton, "auto_tun_button")
        self.mute_checkbox = self.ui_widget.findChild(QCheckBox, "mute_checkBox")
        
        # Labels for display
        self.vfo_a_label = self.ui_widget.findChild(QLabel, "vfo_a_label")
        self.vfo_b_label = self.ui_widget.findChild(QLabel, "vfo_b_label")
    
    def connect_ui_signals(self):
        """Connect UI widget signals to handler methods."""
        # Noise Blanker
        if self.nb_toggle:
            self.nb_toggle.stateChanged.connect(self.on_nb_toggle_changed)
        
        if self.nb_level_slider:
            self.nb_level_slider.valueChanged.connect(self.on_nb_level_changed)
        
        if self.nb_depth_slider:
            self.nb_depth_slider.valueChanged.connect(self.on_nb_depth_changed)
        
        # Squelch
        if self.squelch_slider:
            self.squelch_slider.valueChanged.connect(self.on_squelch_changed)
        
        # Audio Volume
        if self.audio_volume:
            self.audio_volume.valueChanged.connect(self.on_volume_changed)
        
        # Speech Processor
        if self.speech_proc_toggle:
            self.speech_proc_toggle.stateChanged.connect(self.on_speech_proc_toggle)
        
        if self.speech_proc_level:
            self.speech_proc_level.valueChanged.connect(self.on_speech_proc_level_changed)
        
        # Auto Tune
        if self.auto_tun_button:
            self.auto_tun_button.clicked.connect(self.on_auto_tune_clicked)
        
        # Mute
        if self.mute_checkbox:
            self.mute_checkbox.stateChanged.connect(self.on_mute_changed)
    
    # UI Event Handlers
    
    def on_nb_toggle_changed(self, state):
        """Handle noise blanker toggle."""
        if self.radio_worker:
            self.request_nb_change.emit(1 if state == Qt.Checked else 0)
    
    def on_nb_level_changed(self, value):
        """Handle noise blanker level change."""
        if self.radio_worker:
            # Convert slider value (0-15) to BCD
            low = value % 10
            high = value // 10
            data = bytes([high * 16 + low, 0x00])
            self.radio_worker.queue_command([0x1A, 0x05, 0x03, 0x02], data)
    
    def on_nb_depth_changed(self, value):
        """Handle noise blanker depth change."""
        if self.radio_worker:
            # Convert slider value (0-9) to BCD
            data = bytes([value, 0x00])
            self.radio_worker.queue_command([0x1A, 0x05, 0x03, 0x03], data)
    
    def on_squelch_changed(self, value):
        """Handle squelch level change."""
        if self.radio_worker:
            self.request_squelch_change.emit(value)
    
    def on_volume_changed(self, value):
        """Handle audio volume change."""
        if self.radio_worker:
            # Convert to 0-255 range
            level = int((value / 100.0) * 255)
            low = level % 10
            high = level // 10
            data = bytes([high * 16 + low, (level // 100)])
            self.radio_worker.queue_command(Commands.AF_LEVEL, data)
    
    def on_speech_proc_toggle(self, state):
        """Handle speech processor toggle."""
        if self.radio_worker:
            data = b"\x00\x01" if state == Qt.Checked else b"\x00\x00"
            self.radio_worker.queue_command([0x1A, 0x05, 0x03, 0x16], data)
    
    def on_speech_proc_level_changed(self, value):
        """Handle speech processor level change."""
        if self.radio_worker:
            data = bytes([value, 0x00])
            self.radio_worker.queue_command([0x1A, 0x05, 0x03, 0x17], data)
    
    def on_auto_tune_clicked(self):
        """Handle auto tune button click."""
        if self.radio_worker:
            # Start auto tuner
            self.radio_worker.queue_command([0x1C, 0x01], b"\x01")
            self.statusBar().showMessage("Auto tuner activated", 3000)
    
    def on_mute_changed(self, state):
        """Handle mute checkbox."""
        if self.radio_worker:
            # Mute by setting AF level to 0 or restoring
            if state == Qt.Checked:
                self.radio_worker.queue_command(Commands.AF_LEVEL, b"\x00\x00")
            else:
                # Restore volume from slider
                if self.audio_volume:
                    self.on_volume_changed(self.audio_volume.value())
    
    def connect_to_radio(self):
        """Show connection dialog and establish radio connection."""
        # Load last used port from settings
        last_port = self.settings.value("last_port", None)
        last_addr = self.settings.value("last_address", 0x8A, type=int)
        
        # Show port selection dialog
        dialog = PortSelectionDialog(self)
        
        # Pre-select last used port if available
        if last_port:
            index = dialog.port_combo.findData(last_port)
            if index >= 0:
                dialog.port_combo.setCurrentIndex(index)
        
        if dialog.exec() == QDialog.Accepted:
            port, addr = dialog.get_selection()
            
            if port is None:
                QMessageBox.warning(
                    self,
                    "No Port Selected",
                    "No serial port available. Please connect your radio and try again."
                )
                return
            
            # Save settings
            self.settings.setValue("last_port", port)
            self.settings.setValue("last_address", addr)
            
            # Start radio worker thread
            self.start_radio_worker(port, addr)
        else:
            # User cancelled - exit application
            sys.exit(0)
    
    def start_radio_worker(self, port: str, addr: int):
        """Start the radio communication worker thread."""
        self.radio_worker = RadioWorker(port, addr)
        
        # Connect worker signals
        self.radio_worker.connection_status.connect(self.on_connection_status)
        self.radio_worker.frequency_updated.connect(self.on_frequency_updated)
        self.radio_worker.s_meter_updated.connect(self.on_s_meter_updated)
        self.radio_worker.power_meter_updated.connect(self.on_power_meter_updated)
        self.radio_worker.parameter_updated.connect(self.on_parameter_updated)
        self.radio_worker.error_occurred.connect(self.on_error)
        
        # Connect GUI signals to worker
        self.request_frequency_change.connect(self.radio_worker.set_frequency)
        self.request_ptt_change.connect(self.radio_worker.set_ptt)
        self.request_nb_change.connect(self.radio_worker.set_noise_blanker)
        self.request_nr_change.connect(self.radio_worker.set_noise_reduction)
        self.request_squelch_change.connect(self.radio_worker.set_squelch_level)
        
        # Start thread
        self.radio_worker.start()
    
    @Slot(bool, str)
    def on_connection_status(self, success: bool, message: str):
        """Handle connection status updates."""
        if success:
            self.statusBar().showMessage(message)
        else:
            QMessageBox.critical(
                self,
                "Connection Error",
                f"Failed to connect to radio:\n{message}"
            )
            # Allow user to try again
            self.connect_to_radio()
    
    @Slot(int)
    def on_frequency_updated(self, hz: int):
        """Handle frequency updates from radio."""
        mhz = hz / 1e6
        freq_str = f"{mhz:.3f} MHz"
        
        # Update VFO A label if it exists
        if self.vfo_a_label:
            self.vfo_a_label.setText(freq_str)
        
        self.statusBar().showMessage(f"Frequency: {freq_str}")
    
    @Slot(int)
    def on_s_meter_updated(self, value: int):
        """Handle S-meter updates."""
        # Update S-meter display if widget exists
        # Convert 0-255 value to S-units (0-9+)
        s_units = int((value / 255.0) * 9)
        # Could update a progress bar or label here
    
    @Slot(int)
    def on_power_meter_updated(self, value: int):
        """Handle power meter updates."""
        # Update power meter display if widget exists
        pass
    
    @Slot(str, int)
    def on_parameter_updated(self, param_name: str, value: int):
        """Handle parameter updates from radio."""
        # Update UI widgets based on parameter
        pass
    
    @Slot(str)
    def on_error(self, message: str):
        """Handle errors from radio worker."""
        self.statusBar().showMessage(f"Error: {message}", 5000)
    
    def closeEvent(self, event):
        """Handle window close event - cleanup."""
        if self.radio_worker:
            self.radio_worker.stop()
        
        # Save window geometry
        self.settings.setValue("geometry", self.saveGeometry())
        self.settings.setValue("windowState", self.saveState())
        
        event.accept()


def main():
    """Application entry point."""
    app = QApplication(sys.argv)
    
    # Set application metadata
    app.setOrganizationName("F8101Control")
    app.setApplicationName("F8101 Radio Control")
    
    # Create and show main window
    window = F8101MainWindow()
    window.show()
    
    # Start event loop
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
