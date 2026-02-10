'''
Project to communicate with F8101

Conformant with Icom CI-V

Requires:
f8101serial

Purpose:
establish full get/set control of F8101 from computer
    get any setting currently on the F8101
    set any setting on the F8101
    
get/set memories for channels, networks, and station IDs 

GUI:

'''
import time
import serial
import sys


class F8101(object):
    def __init__(self, devname, civ):
        # F8101 pre-defined address: 0x8A
        self.civ = civ # 0x8A

        #replace this with call to f8101serial? 
        self.port = serial.Serial(port=devname,
                                  timeout=2,
                                  baudrate=38400,
                                  parity=serial.PARITY_NONE,
                                  bytesize=serial.EIGHTBITS,
                                  stopbits=serial.STOPBITS_ONE)

        #self.port.close()
        self.rx()

        self.printinfo()

    # fetch various parameters from the radio and print them.
    # for many of them you have to be in MGR mode.
    def printinfo(self):
        
        a = self.cmd([ 0x03 ], b"")
        hz = self.parse_freq(a)
        print("freq %d" % (hz))

        a = self.cmd([ 0x1A, 0x34 ], b"")
        mode = a[1] + 256*a[0]
        print("TX/RX Mode %04x" % (mode)) 

        a = self.cmd([ 0x1A, 0x37 ], b"")
        x = a[1] + 256*a[0]
        print("TX status %04x" % (x)) 

        a = self.cmd([ 0x1C, 0x00 ], b"")
        print("Current PTT status %02x" % (a[0])) # 00 RX, 01 PTT TX

        if False:
            a = self.cmd([ 0x1C, 0x00 ], b"\x01") # transmit!
            time.sleep(3)
            a = self.cmd([ 0x1C, 0x00 ], b"\x00") # receive

        a = self.cmd([ 0x1C, 0x01 ], b"")
        print("tuner %02x" % (a[0]))  # 00 on, 01 through

        cc = [
            [ "preamp", 0x03, 0x05 ],
            [ "tuner", 0x03, 0x14 ],
            [ "ptt tune", 0x03, 0x015 ],
            [ "power", 0x03, 0x07 ],
            [ "NB", 0x03, 0x01 ],
            [ "NR on/off", 0x16, 0x40],
            [ "agc", 0x03, 0x06 ],
            [ "squelch", 0x15, 0x01],
            [ "s-meter", 0x15, 0x02],
            [ "power meter level", 0x15, 0x11],
            [ "fan", 0x03, 0x08 ],
            [ "usb enabled", 0x08, 0x00 ],
            [ "usb filter", 0x08, 0x02 ],
            [ "usb source", 0x08, 0x03 ],
            [ "home", 0x19, 0x04 ],
        ]

        for c in cc:
            a = self.cmd([ 0x1A, 0x05, c[1], c[2] ], b"")
            if len(a) == 2:
                x = a[1] + 256*a[0]
                print("%s %04x" % (c[0], x))
            else:
                print("%s ???" % (c[0]))

        #self.cmd([ 0x07, 0x00 ], b"") # Set VFO A -- works
        #self.cmd([ 0x03 ], b"") # read operating freq -- works
        #self.cmd([ 0x1A, 0x35 ], b"\x80\x67\x45\x23") # set freq -- works

    # given a bytearray from self.cmd() of the
    # 03 of 1A 35 command, return Hz.
    def parse_freq(self, a):
        hz = 0
        hz += 1 * ((a[0] >> 0) & 0xf)
        hz += 10 * ((a[0] >> 4) & 0xf)
        hz += 100 * ((a[1] >> 0) & 0xf)
        hz += 1000 * ((a[1] >> 4) & 0xf)
        hz += 10000 * ((a[2] >> 0) & 0xf)
        hz += 100000 * ((a[2] >> 4) & 0xf)
        hz += 1000000 * ((a[3] >> 0) & 0xf)
        hz += 10000000 * ((a[3] >> 4) & 0xf)
        hz += 100000000 * ((a[4] >> 0) & 0xf)
        hz += 1000000000 * ((a[4] >> 4) & 0xf)
        return hz

    # drain and discard any leftover input.
    def drain(self):
        n = self.port.in_waiting
        if n != 0:
            print("draining %d" % (n))
        self.port.read(size=n)
        
    # send a command, wait for the reply,
    # return any replied data as a bytearray,
    # or True for a simple OK reply, or False for
    # an NG error.
    # cmd is an array of integers, e.g. [ cmd, subcmd, category, item ].
    def cmd(self, cmd, data):
        self.drain()

        # python3's serial module wants bytes, not str.
        s = b""
        s += b"\xfe\xfe%c\xe0" % (self.civ)
        s += bytearray(cmd)
        if data != None:
            s += data
        s += b"\xfd"
        self.port.write(s)
        time.sleep(0.01)

        # wait for the reply
        # OK:    fe fe e0 8a fb fd
        # error: fe fe e0 8a fa fd
        # reply to 0x03: fe fe e0 8a 03 80 67 45 23 00 fd

        buf = b""
        while True:
            x = self.port.read(size=1)
            if len(x) == 0:
                # timeout
                sys.stderr.write("F8101 reply read timeout\n")
                return False
            buf += x
            fefe = buf.rfind(b"\xfe\xfe")
            if fefe != -1 and buf.endswith(b"\xfd"):
                # avoid python2/python3 ord() difficulty
                a = bytearray(buf[fefe:])
                if a[2] == 0xe0 and a[3] == self.civ:
                    if False:
                        for x in a:
                            sys.stderr.write("%02x " % (x))
                        sys.stderr.write("\n")
                    # from radio to us
                    if len(a) == 6 and a[4] == 0xFB: # OK - Fine Business
                        return True
                    if len(a) == 6 and a[4] == 0xFA: # NG - FAult
                        sys.stderr.write("F8101 NG %s %s\n" % (cmd, data))
                        return False
                    if a[4:4+len(cmd)] == bytearray(cmd):
                        i0 = 4 + len(cmd)
                        return a[i0:len(a)-1]
  
    # send a no-op command and wait for the response.
    # no need for this since all commands are synchronous.
    def sync(self):
        pass

    def tx(self):
        # seems to both switch audio input to USB sound card,
        # and to activate VOX, so PTT isn't needed.
        self.cmd([ 0x1A, 0x37 ], b"\x00\x02") # TX by ACC PTT

        # simulate PTT
        # not needed when PTT ACC set.
        #self.cmd([ 0x1C, 0x00 ], b"\x01")

        if False:
            a = self.cmd([ 0x1A, 0x37 ], b"")
            x = a[1] + 256*a[0]
            print("TX status %04x" % (x)) 


    def rx(self):
        # release PTT -- return to receive mode
        self.cmd([ 0x1C, 0x00 ], b"\x00")
        self.cmd([ 0x1A, 0x37 ], b"\x00\x00") # TX by PTT

    # encode a frequency in hz in BCD.
    def bcd(self, hz):
        hz = int(hz)
        s = b""
        for i in range(0, 5):
            d0 = hz % 10
            hz //= 10
            d1 = hz % 10
            hz //= 10
            s += bytearray([d1*16+d0]) # chr(d1*16 + d0)
        return s

    # set the frequeny in Hz for vfo=0 (A) or vfo=1 (B / sub-receiver).
    # does not wait.
    def setf(self, vfo, fr):
        data = self.bcd(fr)
        self.cmd( [ 0x1A, 0x35 ], data )
    '''
    def set_usb_data(self):
        xxx
    '''

if __name__ == '__main__':
    radio = F8101(devname = "COM6", civ = 0x8A)
    radio.setf(0, 10000000)
    radio.port.close() 
