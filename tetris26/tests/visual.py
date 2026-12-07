"""Read emulator captures and check exact source glyph pixels."""
from pathlib import Path
import sys
from reference6502 import symbols

build=Path(sys.argv[1])
sym=symbols(build/'original.sym')
rom=(build/'original.bin').read_bytes()

def source(name,size):
    idx=sym[name]-0xf800
    return rom[idx:idx+size]

def pixel(picture,x,y):
    idx=(y*320+x)*3
    return tuple(picture[idx:idx+3])

def capture(core,frame):
    header=b'P6\n320 240\n255\n'
    raw=(build/f'{core}-{frame}.ppm').read_bytes()
    assert raw.startswith(header) and len(raw)==len(header)+320*240*3
    return raw[len(header):]

ink=tuple(((0x7b49>>n)&31)*255//31 for n in (10,5,0))
paper=tuple(((0x0844>>n)&31)*255//31 for n in (10,5,0))

def check_rows(picture, x, y, rows):
    for dy, row in enumerate(rows):
        for dx, bit in enumerate(row):
            for py in (0,1):
                for px in (0,1):
                    assert pixel(picture,x+2*dx+px,y+2*dy+py) == (ink if bit=='1' else paper), (x,y,dx,dy)

def message(label, n, offset=0):
    return [f'{l:08b}'+f'{r:08b}'[::-1] for l,r in
            zip(source(label+'pf1',offset+n)[offset:],source(label+'pf2',offset+n)[offset:])]

def score_rows(value):
    digits=source('digits',50)
    return [''.join(f'{digits[digit*5+y]>>4:04b}' for digit in value) for y in range(5)]

for core in ('vdream','veesem'):
    score=capture(core,25)
    check_rows(score,184,80,score_rows((0,1,0,5)))
    check_rows(score,184,120,message('mess',5,15))
    scored_game=capture(core,360)
    check_rows(scored_game,184,80,score_rows((0,0,0,1)))
    check_rows(scored_game,184,120,message('mess',5))
    check_rows(capture(core,790),184,120,message('end',11))
    print(f'{core}: source glyph pixels match controller score, fixture score, and all captured messages')
