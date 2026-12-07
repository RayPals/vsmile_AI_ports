#!/usr/bin/env python3
"""Assemble the original and lower its gameplay paths to static unSP code."""
import argparse
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tests'))
from reference6502 import symbols
from py65.devices.mpu6502 import MPU
from graphics import graphics


def tool(name, fallback):
    return os.environ.get(name.upper()) or shutil.which(name) or str(fallback)

def lower(rom, sym):
    """Each instruction has a static native label. No guest fetch or dispatch at runtime."""
    base = 0xf800
    table = 0xe000 - sym['mask1']
    result = []
    def emit(*lines):
        result.extend(lines)
    def load_operand(addr, mode):
        if mode == 'imm':
            return [f'ld r4, #{addr}']
        if mode == 'acc':
            return ['ld r4, r1']
        if addr in (sym['SWCHA'], sym['SWCHB'], sym['INPT4'], sym['INTIM']):
            assert mode in ('abs', 'zpg')
            return [f'ld r4, [{dict(zip((sym[k] for k in ("SWCHA", "SWCHB", "INPT4", "INTIM")), ("joy", "switches", "fire", "zero")))[addr]}]']
        return address_of(addr, mode) + ['ld r4, [bp]']
    def address_of(addr, mode):
        if mode == 'iny':
            return [f'ld bp, [RAM+{addr+1}]', 'ld bp, bp lsl 4', 'ld bp, bp lsl 4',
                    f'add bp, [RAM+{addr}]', f'add bp, #{table & 65535}', 'add bp, r3']
        mapped = addr + (table if addr >= sym['mask1'] else 0x100)
        seq = [f'ld bp, #{mapped}']
        if mode in ('abx', 'zpx', 'aby', 'zpy'):
            seq.append('add bp, ' + ('r2' if mode.endswith('x') else 'r3'))
        else:
            assert mode in ('abs', 'zpg'), mode
        return seq
    def nz(reg):
        emit(f'st {reg}, [nz]')
    def jump(branch, target, pc):
        emit(f'{branch} next_{pc:04x}', f'goto src_{target:04x}', f'next_{pc:04x}:')
    # Startup after the entropy fold, pre-display score/message, and overscan/game routines.
    ranges = [(sym['clear']-5, sym['frame']), (sym['frame'], sym['vb']),
              (sym['playing']-9, sym['randomblk']+19)]
    # The final RTS is 19 bytes after randomblk.
    for start, end in ranges:
        pc = start
        while pc <= end if start == ranges[-1][0] else pc < end:
            opcode = rom[pc-base]
            op, mode = MPU.disassemble[opcode]
            size = {'imp':1, 'acc':1, 'imm':2, 'zpg':2, 'zpx':2, 'zpy':2, 'rel':2,
                    'abs':3, 'abx':3, 'aby':3, 'iny':2}[mode]
            addr = int.from_bytes(rom[pc-base+1:pc-base+size], 'little')
            after = pc + size
            emit(f'src_{pc:04x}: ; {op} {mode} {addr:04x}')
            if pc == sym['clear']-2:
                # Clear every mirrored RIOT RAM byte except $ff, already seeded.
                emit('ld r4, #0', 'ld bp, #RAM+128', 'clear_ram:',
                     'st r4, [bp++]', 'cmp bp, #RAM+255', 'jne clear_ram', 'ld r2, #0', 'st r2, [nz]',
                     f'goto src_{sym["clear"]+5:04x}')
            elif pc in (sym['clear'], sym['clear']+2, sym['clear']+3):
                pass
            elif pc == sym['resetgame']:
                emit('goto hold_reset')
            elif sym['resetgame'] < pc < sym['checks']:
                pass
            elif pc == sym['random_loop']:
                # Zero-page TIA reads are mirrored in pairs and XOR away.
                emit('ld bp, #RAM+128', 'fold_ram:', 'ld r4, [bp++]', 'xor r1, r4',
                     'cmp bp, #RAM+256', 'jne fold_ram', 'ld r2, #0', 'st r2, [nz]',
                     f'goto src_{sym["random_loop"]+5:04x}')
            elif sym['random_loop'] < pc < sym['random_loop']+5:
                pass
            elif op in ('STA','STX','STY'):
                if addr >= 0x80 or mode != 'zpg':
                    if addr not in (sym['SWACNT'], sym['TIM64T']):
                        emit(*address_of(addr, mode), f'st {dict(A="r1",X="r2",Y="r3")[op[-1]]}, [bp]')
            elif op in ('LDA','LDX','LDY'):
                reg = dict(A='r1',X='r2',Y='r3')[op[-1]]
                emit(*load_operand(addr, mode), f'ld {reg}, r4')
                nz(reg)
            elif op in ('TAY', 'TYA', 'TAX', 'TXA'):
                src, dst = (dict(A='r1',X='r2',Y='r3')[c] for c in (op[1],op[2]))
                emit(f'ld {dst}, {src}')
                nz(dst)
            elif op in ('INY','INX','DEX','DEY','INC','DEC'):
                reg = {'INY':'r3','INX':'r2','DEX':'r2','DEY':'r3'}.get(op, 'r4')
                if reg == 'r4':
                    emit(*load_operand(addr, mode))
                emit(f'{"add" if op in ("INY","INX","INC") else "sub"} {reg}, #1', f'and {reg}, #255')
                if reg == 'r4':
                    emit('st r4, [bp]')
                nz(reg)
            elif op in ('AND','ORA','EOR','BIT'):
                emit(*load_operand(addr, mode))
                if op == 'BIT':
                    emit('st r4, [bit_nv]', 'and r4, r1')
                    nz('r4')
                else:
                    emit(f'{dict(AND="and",ORA="or",EOR="xor")[op]} r1, r4')
                    nz('r1')
            elif op in ('CMP','CPX','CPY'):
                reg = {'CMP':'r1','CPX':'r2','CPY':'r3'}[op]
                emit(*load_operand(addr, mode), f'ld bp, {reg}', 'sub bp, r4',
                     'ld r4, #1', 'test bp, #0x8000', f'je cmp_ok_{pc:04x}', 'ld r4, #0', f'cmp_ok_{pc:04x}:',
                     'st r4, [carry6502]', 'and bp, #255')
                nz('bp')
            elif op in ('ASL','LSR'):
                assert mode == 'acc'
                if op == 'ASL':
                    emit('ld r4, r1 lsr 4', 'ld r4, r4 lsr 3', 'ld r1, r1 lsl 1', 'and r1, #255')
                else:
                    emit('ld r4, r1', 'and r4, #1', 'ld r1, r1 lsr 1')
                emit('st r4, [carry6502]')
                nz('r1')
            elif op == 'ADC':
                emit(*load_operand(addr, mode))
                if sym['normscore'] < pc < sym['normscore']+12:
                    emit('call bcd_add')
                else:
                    emit('add r1, r4', 'add r1, [carry6502]', 'ld r4, r1 lsr 4',
                         'ld r4, r4 lsr 4', 'st r4, [carry6502]', 'and r1, #255')
                nz('r1')
            elif op in ('CLC','SEC'):
                emit(f'ld r4, #{int(op=="SEC")}', 'st r4, [carry6502]')
            elif op in ('SED','CLD','TXS'):
                pass  # Decimal is static at its two ADC sites; stack depth is tracked on calls.
            elif op in ('BEQ','BNE','BMI','BPL','BCC','BCS','BVS'):
                flags, mask, inverse = {
                    'BEQ':('nz',255,'jne'), 'BNE':('nz',255,'je'),
                    'BMI':('bit_nv' if pc == 0xfca5 else 'nz',128,'je'),
                    'BPL':('bit_nv' if pc == 0xfc99 else 'nz',128,'jne'),
                    'BCC':('carry6502',1,'jne'), 'BCS':('carry6502',1,'je'),
                    'BVS':('bit_nv',64,'je')}[op]
                emit(f'ld r4, [{flags}]', f'test r4, #{mask}')
                jump(inverse, after + (addr if addr < 128 else addr-256), pc)
            elif op == 'JMP':
                emit('goto tick_done' if addr == sym['frame'] else f'goto src_{addr:04x}')
            elif op == 'JSR':
                # Original return bytes matter to the RAM XOR in random().
                emit('ld bp, [stack6502]', f'ld r4, #{(after-1)>>8}', 'st r4, [bp--]',
                     f'ld r4, #{(after-1)&255}', 'st r4, [bp--]', 'st bp, [stack6502]',
                     f'call src_{addr:04x}')
            elif op == 'RTS':
                emit('ld bp, [stack6502]', 'add bp, #2', 'st bp, [stack6502]', 'retf')
            else:
                raise ValueError((hex(pc), op, mode))
            pc = after
        if start == ranges[0][0]:
            emit('goto reset_done')
        if start == ranges[1][0]:
            emit('goto native_display')
    return '\n'.join(result) + '\n'

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=ROOT/'build')
    parser.add_argument('--source', type=Path, default=ROOT/'reference')
    args = parser.parse_args()
    out, source = args.out.resolve(), args.source.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with (out/'dasm.log').open('w') as log:
        subprocess.run([tool('dasm', ROOT/'build/deps/dasm/bin/dasm'), 'tetris.s', '-f3',
                        f'-o{out}/original.bin', f'-l{out}/original.lst', f'-s{out}/original.sym'],
                       cwd=source, stdout=log, stderr=subprocess.STDOUT, check=True)
    rom = (out/'original.bin').read_bytes()
    assert len(rom) == 2048
    sym = symbols(out/'original.sym')
    asm = (ROOT/'platform.asm').read_text() + lower(rom, sym)
    asm += '\n.org 0xe000\n' + words(rom[sym['mask1']-0xf800:])
    asm += graphics(rom, sym)
    asm += '\n.org 0xfff5\n.dw trap,trap,reset,trap,trap,trap,trap,trap,trap,trap,trap\n'
    (out/'native.asm').write_text(asm)
    with (out/'assembly.log').open('w') as log:
        subprocess.run([tool('naken_asm', ROOT/'build/deps/naken-asm/naken_asm'), '-type', 'bin', '-l',
                        '-o', str(out/'native.payload'), str(out/'native.asm')],
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    payload = (out/'native.payload').read_bytes()
    assert len(payload) == 0x18000
    image = bytearray(4194304)
    image[0x8000:0x8000+len(payload)] = payload
    assert struct.unpack_from('<H', image, 2*0xfff7)[0] == 0x4000
    (out/'Tetris26-VSmile.bin').write_bytes(image)

def words(values):
    return '.dw ' + ','.join(map(str, values)) + '\n'

if __name__ == '__main__':
    main()
