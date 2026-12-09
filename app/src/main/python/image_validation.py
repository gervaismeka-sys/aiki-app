import base64, struct, zlib
from ink_voice import check_png

def validate_png(value):
    check_png(value)
    raw = base64.b64decode(value.split(',', 1)[1], validate=True)
    pos = 8
    first = True
    seen_data = False
    data_finished = False
    chunks = 0
    while pos + 12 <= len(raw):
        n, kind = struct.unpack_from('!I4s', raw, pos)
        end = pos + 12 + n
        if end > len(raw) or chunks >= 4096:
            break
        data = raw[pos + 8:pos + 8 + n]
        crc = struct.unpack_from('!I', raw, pos + 8 + n)[0]
        if zlib.crc32(kind + data) & 4294967295 != crc:
            break
        if first:
            if kind != b'IHDR' or n != 13:
                break
            w, h, depth, color, compression, filtering, interlace = struct.unpack('!IIBBBBB', data)
            if compression or filtering or interlace not in (0, 1) or (color not in (0, 2, 3, 4, 6)) or (depth not in (1, 2, 4, 8, 16)):
                break
            first = False
        elif kind == b'IHDR':
            break
        if kind in (b'tEXt', b'zTXt', b'iTXt', b'eXIf'):
            raise ValueError('Nur Rechenblatt-PNG ohne eingebettete Text- oder Fotometadaten zulässig.')
        if kind == b'IDAT':
            if data_finished:
                break
            seen_data = True
        elif seen_data:
            data_finished = True
        if kind == b'IEND':
            if n == 0 and seen_data and (end == len(raw)):
                return value
            break
        pos = end
        chunks += 1
    raise ValueError('PNG unvollständig oder beschädigt. Bitte Blatt erneut speichern.')
