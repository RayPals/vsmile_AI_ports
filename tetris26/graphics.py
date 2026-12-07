"""Source glyphs and row-coloured PPU tile art."""
def words(values):
    return '.dw ' + ','.join(map(str, values)) + '\n'

def graphics(rom, sym):
    def data(label, count):
        start = sym[label] - 0xf800
        return rom[start:start+count]

    tiles = []
    def tile(pixels):
        pixels = tuple(tuple(row) for row in pixels)
        if pixels not in tiles:
            tiles.append(pixels)
        return tiles.index(pixels)

    def solid(color):
        return tile([[color]*8]*8)

    solid(0) # Tile ID zero is absent.
    solid(1) # Opaque backdrop.
    solid(2) # Empty well.
    solid(3) # Border.
    for color in range(4,10):
        tile([[2 if y==7 or x==7 else 10 if y==0 or x==0 else color
               for x in range(8)] for y in range(8)])

    def stamp(rows, scale=2, color=11):
        width = max(map(len, rows))*scale
        height = len(rows)*scale
        columns = (width+7)//8
        lines = (height+7)//8
        result = []
        for ty in range(lines):
            for tx in range(columns):
                result.append(tile([[
                    color if (hy := (ty*8+y)//scale) < len(rows)
                    and (hx := (tx*8+x)//scale) < len(rows[hy])
                    and rows[hy][hx] == '1' else 1
                    for x in range(8)] for y in range(8)]))
        return columns, lines, result

    def digit(n):
        return [f'{b>>4:04b}' for b in data('digits', 50)[n*5:n*5+5]]

    def pf_stamp(left, right):
        return stamp([f'{a:08b}'+f'{b:08b}'[::-1] for a,b in zip(left,right)])

    tables = []
    for n in range(10):
        tables.extend(stamp(digit(n))[2])
    messages = [([0]*5,[0]*5)]
    for i in range(4):
        messages.append((data('messpf1',20)[i*5:i*5+5],data('messpf2',20)[i*5:i*5+5]))
    messages.append((data('endpf1',11),data('endpf2',11)))
    messages = [pf_stamp(*pair)[2] for pair in messages]

    alphabet = {
        'T': ['111','010','010','010','010'], 'E':['111','100','110','100','111'],
        'R': ['110','101','110','101','101'], 'I':['111','010','010','010','111'],
        'S': ['111','100','111','001','111'], 'C':['111','100','100','100','111'],
        'O': ['111','101','101','101','111'], ' ':['000']*5,
        '2':digit(2), '6':digit(6)
    }
    def title(text, scale, color):
        return stamp(['0'.join(alphabet[c][i] for c in text) for i in range(5)],scale,color)
    static = [(MAP+64+12, *title('TETRIS 26', 3, 12)),
              (MAP+8*64+23,*title('SCORE',2,12))]
    result = '\n.org 0xe400\npalette:\n' + words([
        0x8000,0x0844,0x10a7,0x2a10,0x72a4,0x1ed6,0x4a7c,0x6d6d,0x57a8,0x651b,
        0x6f7b,0x7b49,0x6f9d,0,0,0])
    result += 'digit_tiles:\n' + words(tables)
    result += 'message_tiles:\n' + words(n for m in messages for n in (m+[1]*12)[:12])
    result += 'message_signatures:\n' + words(data('messpf1',20)[::5])
    result += 'static_stamps:\n' + ''.join(words([address,w,h]+values) for address,w,h,values in static)
    result += words([0])
    result += '\n.org 0xe800\ntiles:\n'
    for pixels in tiles:
        result += words((a<<4)|b|(c<<12)|(d<<8)
                        for row in pixels for a,b,c,d in (row[:4],row[4:]))
    assert 0xe800 + len(tiles)*16 < 0xfff5
    return result

MAP = 0x800
