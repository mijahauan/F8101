"""
Icom F8101 Radio Control GUI Application

This application provides a graphical interface to control the Icom F8101
HF transceiver via the CI-V protocol.

Author: Based on existing F8101.ui design
License: See LICENSE file
"""

import sys
import os
from typing import Optional
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QMessageBox, QDialog,
    QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QPushButton
)
from PySide6.QtCore import QThread, Signal, Slot, QSettings, QTimer
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QFile, QIODevice
import serial
import serial.tools.list_ports

from f8101_radio import F8101Radio


class RadioWorker(QThread):
    """
    Worker thread for radio communication.
    Handles all serial communication to keep the GUI responsive.
    """
    
    # Signals for communicating with GUI thread
    connection_status = Signal(bool, str)  # success, message
    frequency_updated = Signal(int)  # frequency in Hz
    parameter_updated = Signal(str, int)  # parameter name, value
    error_occurred = Signal(str)  # error message
    
    def __init__(self, port_name: str, civ_address: int = 0x8A):
        super().__init__()
        self.port_name = port_name
        self.civ_address = civ_address
        self.radio: Optional[F8101Radio] = None
        self._running = True
    
    def run(self):
        """Thread main loop - establishes connection and processes commands."""
        try:
            # Open connection to radio
            self.radio = F8101Radio(self.port_name, self.civ_address, auto_init=True)
            self.connection_status.emit(True, f"Connected to {self.port_name}")
            
            # Initial status read
            self.read_initial_status()
            
            # Keep thread alive for command processing
            while self._running:
                self.msleep(100)  # Sleep 100ms between checks
        
        except serial.SerialException as e:
            self.connection_status.emit(False, f"Serial error: {e}")
        except Exception as e:
            self.connection_status.emit(False, f"Unexpected error: {e}")
        finally:
            if self.radio:
                self.radio.close()
    
    def read_initial_status(self):
        """Read initial radio status and emit signals."""
        if not self.radio:
            return
        
        try:
            # Read frequency
            freq = self.radio.get_frequency()
            if freq:
                self.frequency_updated.emit(freq)
            
            # Read various parameters
            # Add more as needed
            
        except Exception as e:
            self.error_occurred.emit(f"Error reading status: {e}")
    
    def stop(self):
        """Stop the worker thread."""
        self._running = False
        self.wait()
    
    # Command methods (called from GUI thread via signals/slots)
    
    @Slot(int)
    def set_frequency(self, hz: int):
        """Set radio frequency."""
        if self.radio:
            try:
                success = self.radio.set_frequency(hz)
                if success:
                    # Read back to confirm
                    actual = self.radio.get_frequency()
                    if actual:
                        self.frequency_updated.emit(actual)
                else:
                    self.error_occurred.emit("Failed to set frequency")
            except Exception as e:
                self.error_occurred.emit(f"Error setting frequency: {e}")
    
    @Slot(bool)
    def set_ptt(self, transmit: bool):
        """Set PTT state."""
        if self.radio:
            try:
                if transmit:
                    self.radio.tx()
                else:
                    self.radio.rx()
            except Exception as e:
                self.error_occurred.emit(f"Error setting PTT: {e}")


class PortSelectionDialog(QDialog):
    """Dialog for selecting serial port and CI-V address."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select Radio Connection")
        self.setModal(True)
        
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
        self.addr_combo.addItem("0x8A (Default)", 0x8A)
        # Add other common addresses if needed
        addr_layout.addWidget(self.addr_combo)
        layout.addLayout(addr_layout)
        
        # Buttons
        btn_layout = QHBoxLayout()
        connect_btn = QPushButton("Connect")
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
    
    def __init__(self):
        super().__init__()
        
        self.radio_worker: Optional[RadioWorker] = None
        self.settings = QSettings("F8101Control", "F8101GUI")
        
        # Load UI from .ui file
        self.load_ui()
        
        # Setup window
        self.setWindowTitle("Icom F8101 Control")
        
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
        
        # Connect UI signals to slots
        self.connect_ui_signals()
    
    def connect_ui_signals(self):
        """Connect UI widget signals to handler methods."""
        # This will be expanded as we identify widgets in the UI file
        # For now, we'll add connections as we implement features
        pass
    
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
        self.radio_worker.parameter_updated.connect(self.on_parameter_updated)
        self.radio_worker.error_occurred.connect(self.on_error)
        
        # Connect GUI signals to worker
        self.request_frequency_change.connect(self.radio_worker.set_frequency)
        self.request_ptt_change.connect(self.radio_worker.set_ptt)
        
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
        # Update frequency display in UI
        # This will be implemented once we identify the frequency widget
        mhz = hz / 1e6
        self.statusBar().showMessage(f"Frequency: {mhz:.3f} MHz")
    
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
