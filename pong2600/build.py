#!/usr/bin/env python3
"""Generate native unSP assembly; assets derive from MIT Pong2600."""
import pathlib,re,subprocess,struct,os,shutil
P=pathlib.Path(__file__).resolve().parent
P.joinpath('build').mkdir(exist_ok=True)
sdk=P.joinpath('sdk.asm').read_text()
sdk=sdk[:sdk.index('; Application hook example.')].replace('.define SDK_DEMO 1','.define SDK_DEMO 0')
asm=sdk+'''
.define P0 0x30
.define P1 0x31
.define BX 0x32
.define BY 0x33
.define DIR 0x34
.define COOL 0x35
.define S0 0x36
.define S1 0x37
.define PAUSE 0x38
.define WIN 0x39
.define ENABLED 0x3a
.define HIT 0x3b
.define SCORER 0x3c
.define READY 0x3d
app_init:
 ld r1, #palette
 ld r2, #PALETTE_BASE
 ld r3, #16
 call sdk_rom_copy
 ld r1, #1
 ld r2, #MAP_BASE
 ld r3, #MAP_WORDS
 call sdk_fill
 ld r1, #82
 ld r2, #MAP_BASE+5*64
 ld r3, #40
 call sdk_fill
 ld r1, #82
 ld r2, #MAP_BASE+26*64
 ld r3, #40
 call sdk_fill
 ld r1, #83
 ld r2, #MAP_BASE+6*64
 ld r3, #20
field_sides:
 st r1, [r2]
 add r2, #39
 st r1, [r2]
 add r2, #25
 sub r3, #1
 jne field_sides
 ld r1, #84
 ld r2, #MAP_BASE+6*64+20
 ld r3, #20
field_net:
 st r1, [r2]
 add r2, #64
 sub r3, #1
 jne field_net
 ld r1, #tiles >> 6
 st r1, [PAGE1_SEG]
 ld r1, #sprites >> 6
 st r1, [SPRITE_SEG]
 ld r1, #10
 st r1, [PAGE1_CTRL]
 ld r1, #1
 st r1, [SPRITE_CTRL]
 call new_game
 ld r1, #0x5047
 st r1, [READY]
 retf
new_game:
 ld r1, #0
 ld r2, #P0
 ld r3, #13
 call sdk_fill
 ld r1, #80
 st r1, [P0]
 ld r1, #37
 st r1, [P1]
 ld r1, #50
 st r1, [BX]
 ld r1, #140
 st r1, [BY]
 ld r1, #1
 st r1, [ENABLED]
 retf
app_frame:
 ld r1, #0
 st r1, [0x3400]
 st r1, [0x42]
 ld r1, [SDK_PRESSED]
 test r1, #PAD_ENTER
 je no_reset
 call new_game
no_reset:
 ; Source collision latch is from geometry rendered BEFORE movement.
 ld r1, #0
 st r1, [HIT]
 ld r1, [ENABLED]
 cmp r1, #0
 je goals
'''
# Geometric TIA ball/player collision against the original scanline mask.
for i,px in [(0,10),(1,148)]:
 asm+=f''' ld r1, [P{i}]
 st r1, [0x40]
 ld r1, #{px}
 st r1, [0x41]
 call source_hit
 cmp r1, #0
 je hit_end{i}
 ld r1, #{i+1}
 st r1, [HIT]
hit_end{i}:
'''
asm+='''goals:
 ld r1, [BX]
 cmp r1, #157
 jne left_goal
 ld r2, #S0
 ld r3, #100
 ld r4, #0
 call score
left_goal:
 ld r1, [BX]
 cmp r1, #8
 jne move
 ld r2, #S1
 ld r3, #50
 ld r4, #1
 call score
move:
 ld r1, [PAUSE]
 cmp r1, #0
 jne frozen
 ld r1, [BX]
 ld r2, [DIR]
 test r2, #64
 je x_minus
 add r1, #2
x_minus:
 sub r1, #1
 st r1, [BX]
 ld r1, [BY]
 test r2, #128
 je y_minus
 add r1, #2
y_minus:
 sub r1, #1
 st r1, [BY]
 ld r1, #1
 st r1, [ENABLED]
'''
for i,up,down in [(0,'PAD_UP','PAD_DOWN'),(1,'PAD_GREEN','PAD_BLUE')]:
 asm+=f''' ld r1, [P{i}]
 ld r2, [SDK_HELD]
 test r2, #{up}
 je down{i}
 add r1, #2
down{i}:
 test r2, #{down}
 je clamp{i}
 sub r1, #2
clamp{i}:
 cmp r1, #2
 jge max{i}
 ld r1, #2
max{i}:
 cmp r1, #124
 jl store{i}
 ld r1, #123
store{i}:
 st r1, [P{i}]
'''
asm+=''' jmp collisions
frozen:
 ld r1, #0
 st r1, [ENABLED]
collisions:
 ld r1, [COOL]
 cmp r1, #0
 je check_hit
 sub r1, #1
 st r1, [COOL]
 jmp walls
check_hit:
 ld r1, [HIT]
 cmp r1, #0
 je walls
 ld r1, [DIR]
 xor r1, #64
 st r1, [DIR]
 ld r1, #6
 st r1, [0x42]
 ld r1, [HIT]
 cmp r1, #1
 jne right_volume
 ld r1, #10
 st r1, [0x42]
right_volume:
 ld r1, #10
 st r1, [COOL]
walls:
 ld r1, [BY]
 cmp r1, #154
 je bounce
 cmp r1, #2
 jne countdown
bounce:
 ld r1, #6
 st r1, [0x42]
 ld r1, [DIR]
 xor r1, #128
 st r1, [DIR]
countdown:
 ld r1, [PAUSE]
 cmp r1, #0
 je render
 sub r1, #1
 st r1, [PAUSE]
 jne render
 ld r1, [WIN]
 cmp r1, #0
 je render
 call new_game
render:
'''
# Sprites: 8x64 paddles, source sprite top 206-pos-32, hardware center y=128-(top+32)=pos-78
for i,x in [(0,-136),(1,140)]:
 asm+=f''' ld r1, #{i+1}
 st r1, [SPRITE_BASE+{i*4}]
 ld r1, #{x}
 st r1, [SPRITE_BASE+{i*4+1}]
 ld r1, [P{i}]
 sub r1, #78
 st r1, [SPRITE_BASE+{i*4+2}]
 ld r1, #0x30c1
 st r1, [SPRITE_BASE+{i*4+3}]
'''
asm+=''' ld r1, #0
 ld r2, [ENABLED]
 cmp r2, #0
 je ball_hidden
 ld r1, #24
ball_hidden:
 st r1, [SPRITE_BASE+8]
 ld r1, [BX]
 add r1, r1
 sub r1, #156
 st r1, [SPRITE_BASE+9]
 ld r1, [BY]
 sub r1, #80
 st r1, [SPRITE_BASE+10]
 ld r1, #0x3001
 st r1, [SPRITE_BASE+11]
'''
# Decimal scores stored binary equivalent to BCD source. use lookup two-digit tile IDs.
for i,col in [(0,11),(1,25)]:
 asm+=f''' ld r1, [S{i}]
 ld r1, r1 lsl 3
 add r1, #score_table+{i*22*8}
 st r1, [0x43]
 ld r2, #MAP_BASE+{2*64+col}
 ld r3, #4
 call sdk_rom_copy
 ld r1, [0x43]
 add r1, #4
 ld r2, #MAP_BASE+{3*64+col}
 ld r3, #4
 call sdk_rom_copy
'''
asm+=''' ld r1, #0x7110
 st r1, [PALETTE_BASE+6]
 ld r1, #0x1e88
 st r1, [PALETTE_BASE+7]
 ld r1, [PAUSE]
 cmp r1, #0
 je flash_done
 and r1, #7
 cmp r1, #4
 jb flash_done
 ld r2, [SCORER]
 add r2, #PALETTE_BASE+6
 ld r1, #0x7fff
 st r1, [r2]
flash_done:
 call audio
 retf
audio:
 ld r1, [0x42]
 cmp r1, #0
 je audio_done
 ld r2, #0x4040
 cmp r1, #10
 jne audio_volume
 ld r2, #0x406a
audio_volume:
 st r2, [0x3003]
 ld r1, #tone
 st r1, [0x3000]
 ld r1, #0x5000
 st r1, [0x3001]
 ld r1, #127
 st r1, [0x3005]
 ld r1, #0
 st r1, [0x3200]
 ld r1, #17896
 st r1, [0x3204]
 ld r1, #128
 st r1, [0x3401]
 ld r1, #1
 st r1, [0x3415]
 ld r1, #0xffff
 st r1, [0x340b]
 ld r1, #1
 st r1, [0x3400]
audio_done:
 retf
source_hit:
 ld r2, [BY]
 sub r2, [0x40]
 ld r3, #4
hit_row:
 cmp r2, #33
 jae hit_next
 ld r1, #shape_low
 add r1, r2
 ld r4, [r1]
 cmp r4, #99
 je hit_next
 add r4, [0x41]
 ld r1, [BX]
 add r1, #1
 cmp r1, r4
 jb hit_next
 ld r1, #shape_high
 add r1, r2
 ld r4, [r1]
 add r4, [0x41]
 ld r1, [BX]
 cmp r1, r4
 ja hit_next
 ld r1, #1
 retf
hit_next:
 add r2, #1
 sub r3, #1
 jne hit_row
 ld r1, #0
 retf
score:
 st r4, [SCORER]
 st r3, [BX]
 ld r1, [DIR]
 xor r1, #64
 st r1, [DIR]
 ld r1, [r2]
 cmp r1, #20
 jne not_won
 ld r3, #1
 st r3, [WIN]
 ld r3, #160
 jmp set_pause
not_won:
 ld r3, #20
set_pause:
 st r3, [PAUSE]
 add r1, #1
 st r1, [r2]
 retf
palette:
.dw 0x8000,0x0000,0x7fff,0x7110,0x1e88,0x1927,0x7110,0x1e88,0,0,0,0,0,0,0,0
score_table:
'''
for player in range(2):
 for n in range(22):
  a=2+40*player+(n//10)*4;b=2+40*player+(n%10)*4
  asm+=f'.dw {a},{a+1},{b},{b+1},{a+2},{a+3},{b+2},{b+3}\n'
# map blank and digit tiles
ref=P.joinpath('reference/Pong2600.dasm').read_text()
digits=[int(x,16)&15 for x in re.findall(r'\$([0-9A-F]{2})',ref.split('DigitsBitmap ;;')[1].split(';---Graphics')[0])]
def tile(rows):
 out=[]
 for row in rows:
  for k in range(0,len(row),4):
   a,b,c,d=row[k:k+4];out.append((a<<4)|b|(c<<12)|(d<<8))
 return '.dw '+','.join(hex(x) for x in out)+'\n'
asm+='\n.org 0x5000\ntiles:\n'+tile([[0]*8]*8)+tile([[1]*8]*8)
for player in range(2):
 for n in range(10):
  rows=[[1]*16 for _ in range(16)]
  for y in range(5):
   for x in range(4):
    if digits[n*5+y] & (8>>x):
     for dy in range(2):
      for dx in range(3):rows[2+y*2+dy][2+x*3+dx]=6+player
  for ty in range(2):
   for tx in range(2):asm+=tile([r[tx*8:tx*8+8] for r in rows[ty*8:ty*8+8]])
asm+=tile([[5]*8]*8)
asm+=tile([[5 if x<2 else 1 for x in range(8)] for y in range(8)])
asm+=tile([[2 if x==0 and y<4 else 1 for x in range(8)] for y in range(8)])
asm+='\n.org 0x6000\nsprites:\n'+tile([[0]*8]*64)
shape=[int(x,2) for x in re.findall(r'\.byte #%([01]{8})',ref.split('PlayerSprite\n')[1].split('; SetHorizPos')[0])]
for color in (3,4):
 rows=[]
 for y in range(64):
  mask=shape[32-y] if y<33 else 0
  rows.append([color if mask&(128>>x) else 0 for x in range(8)])
 asm+=tile(rows)
asm+=tile([[2 if x<4 and y<4 else 0 for x in range(8)] for y in range(8)])
asm+='\n.org 0x6400\ntone:\n.dw '+','.join(hex(0xb000 if (i//2)%2 else 0x5000) for i in range(160))+',0xffff\n'
asm+='shape_low:\n.dw '+','.join(str(next((x for x in range(8) if mask&(128>>x)),99)) for mask in shape)+'\n'
asm+='shape_high:\n.dw '+','.join(str(max((x for x in range(8) if mask&(128>>x)),default=0)) for mask in shape)+'\n'
asm+='\ntrap:\n goto trap\n.org 0xfff5\n.dw trap,trap,reset,trap,trap,trap,trap,trap,trap,trap,trap\n'
P.joinpath('pong.asm').write_text(asm)
assembler=os.environ.get('NAKEN_ASM') or shutil.which('naken_asm') or str(P/'tools/naken_asm/naken_asm')
subprocess.run([assembler,'-type','bin','-l','-o',str(P/'build/pong.payload'),str(P/'pong.asm')],check=True)
payload=P.joinpath('build/pong.payload').read_bytes()
assert len(payload)==0x18000
rom=bytearray(4194304);rom[0x8000:0x8000+len(payload)]=payload
assert struct.unpack_from('<H',rom,0x1ffee)[0]==0x4000
P.joinpath('build/Pong2600-VSmile.bin').write_bytes(rom)