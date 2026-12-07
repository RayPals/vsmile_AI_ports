#!/usr/bin/env python3
import json
import sys
from pathlib import Path
from reference6502 import Original

ROTATION_ERROR = 'rotation must advance the original piece table by four bytes'

def replay(directory, core, oracle=None):
    original = Original(oracle or directory)
    path = directory / f'{core}.trace'
    assert path.is_file(), 'native cartridge must publish a controller tick trace'
    records = [json.loads(line) for line in path.read_text().splitlines()]
    assert records, 'native trace must contain completed ticks'
    prior = original.bus.ram.hex()
    for tick, record in enumerate(records, 1):
        assert record['tick'] == tick, f'{core}: missing or duplicated native tick {tick}'
        for addr, value in record.get('fixture', []):
            original.bus[addr] = value
        expected, reset = original.tick(record['pad'])
        actual = record['ram']
        assert len(actual) == 256, f'{core}: truncated RAM trace'
        if record['pad'] & 8 and prior[214:216] != expected[214:216]:
            assert actual[214:216] == expected[214:216], ROTATION_ERROR
        if expected != actual:
            changes = [(hex(128+i), a, b) for i, (a,b) in enumerate(zip(bytes.fromhex(expected), bytes.fromhex(actual))) if a != b]
            raise AssertionError(f'{core}: original RAM diverged at tick {tick}: {changes}')
        assert reset == record['reset'], f'{core}: reset hold mismatch at tick {tick}'
        prior = expected
    return records

def coverage(records, core):
    ram = [bytes.fromhex(record['ram']) for record in records]
    if core.endswith('-scoring'):
        assert all('fixture' not in r for r in records)
        changes=[(i+1,s) for i,s in enumerate(ram) if s[0x71] != 0]
        assert changes and changes[0][1][0x71:0x73]==b'\x01\x00', 'controller scoring run must clear one line'
        assert changes[0][1][0x73]==30
        return {'controller_line_clear_tick':changes[0][0], 'controller_score':'0001'}
    if core.endswith('-fixture'):
        assert sum('fixture' in r for r in records) == 1
        idx = next(i for i,r in enumerate(records) if 'fixture' in r)
        assert ram[idx][0x71:0x73] == b'\x05\x01', 'four-line score must carry from 0095 to 0105'
        assert ram[idx][:4] == ram[idx][22:26] == b'\0'*4, 'filled rows must disappear'
        assert ram[idx][0x73] == 30 and ram[idx+30][0x73] == 0, 'message must expire after 30 ticks'
        return {'four_line_bcd': True, 'message_expiry': True}
    changes = [(r['pad'], a,b) for r,a,b in zip(records[1:],ram,ram[1:])]
    assert any(p==16 and b[0x6a]<a[0x6a] for p,a,b in changes), 'decoded Left must move the piece'
    assert any(p==32 and b[0x6a]>a[0x6a] for p,a,b in changes), 'decoded Right must move the piece'
    assert any(p==32 and b[0x6f]%4==2 and b[0x6a]==a[0x6a] for p,a,b in changes), 'wall must reject right movement'
    assert any(p==8 and b[0x6b]!=a[0x6b] for p,a,b in changes), ROTATION_ERROR
    assert any(p==128 and b[0x6f]%4==2 and b[0x69]+1==a[0x69] for p,a,b in changes), 'Down must soft drop'
    assert any(p==0 and b[0x6f]==16 and b[0x69]+1==a[0x69] for p,a,b in changes), 'gravity must drop'
    assert any(p==128 and b[0x6e]!=a[0x6e] for p,a,b in changes), 'locking must advance PRNG'
    gameover = next(i for i,s in enumerate(ram) if s[0x73]==255)
    press = next(i for i,r in enumerate(records) if r['reset'])
    assert press>gameover and all(s[:44]==ram[gameover][:44] for s in ram[gameover:press]), 'game over must freeze the well'
    release = next(i for i in range(press,len(records)) if not records[i]['reset'])
    assert release-press >= 2 and all(records[i]['pad'] & 256 for i in range(press,release))
    assert ram[release][:88]==bytes(88) and ram[release][0x6f]==16, 'Enter release must recreate start state'
    assert ram[release][0x6e] == ram[0][0x6e], 'reset must use the explicit seed'
    assert all('fixture' not in r for r in records)
    return {'game_over_tick':gameover+1,'reset_press_tick':press+1,'reset_release_tick':release+1,
            'left_right_rotation_wall_gravity_soft_drop_lock':True}

if __name__ == '__main__':
    try:
        directory, core = Path(sys.argv[1]), sys.argv[2]
        records = replay(directory, core, Path(sys.argv[3]) if len(sys.argv)>3 else None)
        print(json.dumps({'trace':core, 'matched_ticks':len(records),
                          **coverage(records, core)}))
    except AssertionError as error:
        sys.exit(str(error))
