"""Package distributable sources and verify an extracted, byte-exact rebuild."""
import pathlib,zipfile,subprocess,os,hashlib,shutil
P=pathlib.Path(__file__).resolve().parent
D=P/'dist';D.mkdir(exist_ok=True)
zipname=D/'Pong2600-VSmile-source.zip'
files=[P/x for x in ('README.md','LICENSE','SDK-LICENSE','build.py','sdk.asm','pong.asm','verify.sh','package.py')]
files+=list((P/'reference').glob('*'))+list((P/'tests').glob('*'))
files+=[p for p in (P/'build').glob('*') if p.suffix in ('.bin','.log','.csv','.png') or p.name=='SHA256SUMS']
# Atari's reference cartridge is generated only for logic tests, not a second playable deliverable.
files=[p for p in files if p.is_file() and p.name!='atari.bin']
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(files):z.write(p,'Pong2600-VSmile/'+str(p.relative_to(P)))
extract=D/'rebuild-check'
if extract.exists():shutil.rmtree(extract)
with zipfile.ZipFile(zipname) as z:
 assert z.testzip() is None
 z.extractall(extract)
subprocess.run(['python3','build.py'],cwd=extract/'Pong2600-VSmile',check=True,env=os.environ)
rom=P/'build/Pong2600-VSmile.bin'
a=rom.read_bytes();b=(extract/'Pong2600-VSmile/build/Pong2600-VSmile.bin').read_bytes()
assert a==b
shutil.copy2(rom,D/rom.name)
shutil.copy2(P/'build/Pong2600-VSmile.png',D/'Pong2600-VSmile.png')
for p in (D/rom.name,zipname,D/'Pong2600-VSmile.png'):
 print(p,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
print('ZIP CRC PASS; extracted source rebuild BYTE-EXACT PASS')
