#!/usr/bin/env python3
'''
check serial ports
find radio -- use Model or SN?
get current settings

'''

# import serial for comport functions
from serial import Serial, SerialException
import serial.tools.list_ports

import sys
import glob
import os

def mylist_ports():
    """ Lists serial port names

        :raises EnvironmentError:
            On unsupported or unknown platforms
        :returns:
            A list of the serial ports available on the system
    """
    if sys.platform.startswith('win'):
        print("looks like this is a Windows box.")
        ports = ['COM%s' % (i + 1) for i in range(256)]
    elif sys.platform.startswith('linux') or sys.platform.startswith('cygwin'):
        # this excludes your current terminal "/dev/tty"
        print("looks like this is a Linux box.")
        ports = glob.glob('/dev/tty[A-Za-z]*')
    elif sys.platform.startswith('darwin'):
        print("looks like this is a Mac.")
        ports = glob.glob('/dev/tty.*')
    else:
        raise EnvironmentError('Unsupported platform')

    result = []
    for port in ports:
        try:
            s = Serial(port)
            s.close()
            result.append(port)
        except (OSError, SerialException):
            pass
    return result

def mycomports(): # does not exclude busy ports
    ports = serial.tools.list_ports.comports()
    print(ports)
    if len(ports) == 0:
        return [ ]
    if type(ports[0]) == tuple: #when does this happen?
        b = [ ]
        for port in ports:
            try:
                test = Serial(port)
                test.close()
                b.append(port[0])
            except (OSError, SerialException):
                pass
        return b
    else:
        b = [ ]
        for port in ports:
            try:
                test = Serial(port)
                test.close()
                b.append(port[0])
            except (OSError, SerialException):
                pass
            b.append(port.device)
        return b
    
def available_ports():
    
    ports = []
    
    '''
    usb_serial_ports = filter(
        (lambda x: x.startswith('ttyUSB')),
        os.listdir('/dev'))
    
    for p in usb_serial_ports:
        ports.append(serial_for_url('/dev/'+p, do_not_open=True))
    '''

    """
    also check for old school serial ports, my hope is that this will enable
    both USB serial adapters and standard serial ports

    Scans COM1 through COM255 for available serial ports

    returns a list of available ports
    """
    if sys.platform.startswith('win'):
        print("looks like this is a Windows box.")
        ports = ['COM%s' % (i + 1) for i in range(256)]
    elif sys.platform.startswith('linux') or sys.platform.startswith('cygwin'):
        # this excludes your current terminal "/dev/tty"
        print("looks like this is a Linux box.")
        ports = glob.glob('/dev/tty[A-Za-z]*')
    elif sys.platform.startswith('darwin'):
        print("looks like this is a Mac.")
        ports = glob.glob('/dev/tty.*')
    else:
        raise EnvironmentError('Unsupported platform')

    for port in ports:
        try:
            p = Serial(port)
            p.close()
            ports.append(port)
        except SerialException:
            print('Cannot open ' + port)
            pass
    return ports

# Run program
if __name__ == '__main__':
#    print(mylist_ports())
    print(mycomports())
#    print(available_ports())

    