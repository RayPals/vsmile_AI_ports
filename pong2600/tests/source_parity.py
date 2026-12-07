"""Execute ORIGINAL assembled 6502 overscan against native core traces.
TIA raster is substituted with source-mask geometric collision latches;
RIOT timer is always finished. This tests original CPU game logic, not TIA timing.
"""
from pathlib import Path
import csv,re
from py65.devices.mpu6502 import MPU
P=Path(__file__).resolve().parents[1]
syms={m[1]:int(m[2],16) for m in re.finditer(r'^(\S+)\s+([0-9a-f]{4})',(P/'build/atari.sym').read_text(),re.M)}
rom=(P/'build/atari.bin').read_bytes()
start=0xf000+rom.index(bytes.fromhex('f8 a5 94 c9 9d'))
fields=['PosPlayer0','PosPlayer1','BallPosX','BallPosY','BallDirection','BallDirCounter','Score0','Score1','CountScoreFrame','PlayerWin','BallEnable']
shape=rom[syms['PlayerSprite']-0xf000:syms['PlayerSprite']-0xf000+33]
def hit(x,y,p,px):
 return any(0<=y+row-p<33 and shape[y+row-p]&(128>>col) and x<=px+col<=x+1 for row in range(4) for col in range(8))
class Bus:
 def __init__(self,values,held):
  self.ram=[0]*65536;self.ram[0xf000:0xf000+len(rom)]=rom
  self.latch=[0,0]
  a,b,x,y,*_=values
  if values[10]:self.latch=[64*hit(x,y,a,10),64*hit(x,y,b,148)]
  self.joy=255
  for native,atari in [(64,16),(128,32),(1,1),(2,2)]:
   if held&native:self.joy&=~atari
  for i,(key,value) in enumerate(zip(fields,values)):
   if i in (6,7):value=(value//10)*16+value%10
   if i==10:value*=2
   self.ram[syms[key]]=value
 def __getitem__(self,a):
  if a==0x280:return self.joy
  if a==0x282:return 255
  if a==0x284:return 0
  if a in (2,3):return self.latch[a-2]
  if 0x100<=a<0x200:a &=255
  return self.ram[a]
 def __setitem__(self,a,v):
  if 0x100<=a<0x200:a &=255
  if a==0x2c:self.latch=[0,0]
  self.ram[a]=v
for core in ('vdream','veesem'):
 count=0
 for row in csv.reader((P/f'build/{core}-trace.csv').open()):
  nums=list(map(int,row));old=nums[:11];held=nums[11];want=nums[12:]
  bus=Bus(old,held);cpu=MPU(memory=bus,pc=start)
  for n in range(10000):
   cpu.step()
   if cpu.pc==syms['NextFrame']:break
  else:raise AssertionError('6502 did not complete overscan')
  got=[bus[syms[key]] for key in fields]
  for i in (6,7):got[i]=(got[i]>>4)*10+(got[i]&15)
  got[10]//=2
  assert got==want,(core,count,old,held,got,want)
  count+=1
 assert count>1000
 print(f'{core}: ORIGINAL 6502 assembly parity PASS: {count} native ticks, all 11 state fields')
