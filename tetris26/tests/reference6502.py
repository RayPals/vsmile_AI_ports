"""Independent execution of the assembled original. No game rules implemented here."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

def symbols(path):
    result = {}
    for line in Path(path).read_text().splitlines()[1:-1]:
        name, addr, *_ = line.split()
        result[name] = int(addr, 16)
    return result

class Bus:
    def __init__(self, rom):
        self.rom = rom
        self.ram = bytearray(128)
        self.pad = 0

    def __getitem__(self, address):
        if address >= 0xf800:
            return self.rom[address - 0xf800]
        if address == 0x280:
            return 0xff ^ (0x40 if self.pad & 16 else 0) ^ (0x80 if self.pad & 32 else 0) ^ (0x20 if self.pad & 128 else 0)
        if address == 0x282:
            return 0xfe if self.pad & 256 else 0xff
        if address == 0x284:
            return 0  # Timer waits only delimit the phases in this reference.
        if address & 0x80:
            return self.ram[address & 127]
        if address & 0x3f == 0x3c:
            return 0 if self.pad & 8 else 128
        return 0

    def __setitem__(self, address, value):
        if address < 0x200 and address & 0x80:
            self.ram[address & 127] = value

class Original:
    def __init__(self, directory):
        self.sym = symbols(directory / 'original.sym')
        self.bus = Bus((directory / 'original.bin').read_bytes())
        self.cpu = MPU(memory=self.bus)
        self.restart()

    def run_until(self, *addresses):
        for _ in range(18000):
            if self.cpu.pc in addresses:
                return
            self.cpu.step()
        raise AssertionError(f'Original phase timed out at {self.cpu.pc:04x}')

    def restart(self):
        # Inject the explicit result of the original power-on entropy fold.
        self.bus[0xff] = 0x5a
        self.cpu.p &= ~self.cpu.DECIMAL
        self.cpu.pc = self.sym['clear'] - 5
        self.run_until(self.sym['frame'])

    def tick(self, pad):
        self.bus.pad = pad
        frame, reset = (self.sym[k] for k in ('frame', 'resetgame'))
        if self.cpu.pc == reset:
            if not pad & 256:
                self.restart()
        else:
            assert self.cpu.pc == frame
            self.cpu.step()
            self.run_until(frame, reset)
        return self.bus.ram.hex(), int(self.cpu.pc == reset)
