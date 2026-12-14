"""Decodificador JPEG mínimo (baseline, Huffman) en Python puro, para las teselas de Earth Engine.

Earth Engine entrega cada tesela en el formato más pequeño: PNG si tiene alguna zona transparente y JPEG si está
cubierta por completo. En el mapa de todo el estado, las teselas del centro (Toluca, el Valle de México…) quedan
completamente dentro del territorio y llegan en JPEG; el servidor solo leía PNG y esas zonas quedaban en blanco.

Solo se necesita lo que usa Earth Engine: JPEG baseline (SOF0/SOF1) con tablas Huffman, cualquier submuestreo de
color y, si existe, intervalo de reinicio. Entrega los planos Y, Cb y Cr a resolución completa; quien llama decide
la clase de cada píxel (ver composite_tiles.read_classes). La transformada inversa sigue la de stb_image.
"""
import re

# Posición natural (fila × 8 + columna) del coeficiente k en orden zigzag.
ZIGZAG = [0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21,
          28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61,
          54, 47, 55, 62, 63]
MASKS = [(1 << n) - 1 for n in range(65)]
_LUTS = {}  # tablas Huffman ya construidas (Earth Engine usa siempre las mismas)


def _lut(counts, symbols):
    """Tabla de 65 536 entradas: los 16 bits siguientes → longitud del código << 8 | símbolo (0 = código inválido)."""
    key = bytes(counts) + bytes(symbols)
    lut = _LUTS.get(key)
    if lut is None:
        lut = [0] * 65536; code = 0; k = 0
        for length in range(1, 17):
            for _ in range(counts[length - 1]):
                span = 1 << (16 - length); start = code * span
                lut[start:start + span] = [length << 8 | symbols[k]] * span
                k += 1; code += 1
            code <<= 1
        _LUTS[key] = lut
    return lut


def _scan_segments(data, pos):
    """Datos comprimidos desde pos hasta el siguiente marcador que no sea de reinicio, sin bytes de relleno."""
    end = pos
    while True:
        end = data.index(b'\xff', end)
        nxt = data[end + 1]
        if nxt == 0 or 0xD0 <= nxt <= 0xD7: end += 2; continue
        break
    return [s.replace(b'\xff\x00', b'\xff') + b'\x00' * 8 for s in re.split(rb'\xff[\xd0-\xd7]', data[pos:end])]


def _clamp(v):
    return 0 if v < 0 else 255 if v > 255 else v


def _idct(blk, plane, off, stride):
    """IDCT 8 × 8 entera (como stb_image) del bloque ya decuantizado, escrita en plane desde off."""
    v = [0] * 64
    for i in range(8):
        s0, s1, s2, s3, s4, s5, s6, s7 = blk[i], blk[8 + i], blk[16 + i], blk[24 + i], blk[32 + i], blk[40 + i], blk[48 + i], blk[56 + i]
        if not (s1 or s2 or s3 or s4 or s5 or s6 or s7):
            d = s0 * 4
            v[i] = v[8 + i] = v[16 + i] = v[24 + i] = v[32 + i] = v[40 + i] = v[48 + i] = v[56 + i] = d
            continue
        p1 = (s2 + s6) * 2217; t2 = p1 + s6 * -7567; t3 = p1 + s2 * 3135
        t0 = (s0 + s4) * 4096; t1 = (s0 - s4) * 4096
        x0 = t0 + t3 + 512; x3 = t0 - t3 + 512; x1 = t1 + t2 + 512; x2 = t1 - t2 + 512
        p3 = s7 + s3; p4 = s5 + s1; p1 = s7 + s1; p2 = s5 + s3; p5 = (p3 + p4) * 4816
        a0 = s7 * 1223; a1 = s5 * 8410; a2 = s3 * 12586; a3 = s1 * 6149
        p1 = p5 + p1 * -3685; p2 = p5 + p2 * -10497; p3 = p3 * -8034; p4 = p4 * -1597
        a3 += p1 + p4; a2 += p2 + p3; a1 += p2 + p4; a0 += p1 + p3
        v[i] = (x0 + a3) >> 10; v[56 + i] = (x0 - a3) >> 10; v[8 + i] = (x1 + a2) >> 10; v[48 + i] = (x1 - a2) >> 10
        v[16 + i] = (x2 + a1) >> 10; v[40 + i] = (x2 - a1) >> 10; v[24 + i] = (x3 + a0) >> 10; v[32 + i] = (x3 - a0) >> 10
    bias = 65536 + (128 << 17)
    for r in range(8):
        s0, s1, s2, s3, s4, s5, s6, s7 = v[r * 8:r * 8 + 8]
        p1 = (s2 + s6) * 2217; t2 = p1 + s6 * -7567; t3 = p1 + s2 * 3135
        t0 = (s0 + s4) * 4096; t1 = (s0 - s4) * 4096
        x0 = t0 + t3 + bias; x3 = t0 - t3 + bias; x1 = t1 + t2 + bias; x2 = t1 - t2 + bias
        p3 = s7 + s3; p4 = s5 + s1; p1 = s7 + s1; p2 = s5 + s3; p5 = (p3 + p4) * 4816
        a0 = s7 * 1223; a1 = s5 * 8410; a2 = s3 * 12586; a3 = s1 * 6149
        p1 = p5 + p1 * -3685; p2 = p5 + p2 * -10497; p3 = p3 * -8034; p4 = p4 * -1597
        a3 += p1 + p4; a2 += p2 + p3; a1 += p2 + p4; a0 += p1 + p3
        o = off + r * stride
        plane[o:o + 8] = bytes((_clamp((x0 + a3) >> 17), _clamp((x1 + a2) >> 17), _clamp((x2 + a1) >> 17), _clamp((x3 + a0) >> 17),
                                _clamp((x3 - a0) >> 17), _clamp((x2 - a1) >> 17), _clamp((x1 - a2) >> 17), _clamp((x0 - a3) >> 17)))


def decode_jpeg(data):
    """→ (ancho, alto, [Y, Cb, Cr], submuestreo) con cada plano como bytearray de ancho × alto (uno solo si es en grises).

    submuestreo = (sx, sy) del color respecto a la luminancia: (2, 2) en las teselas de Earth Engine (4:2:0)."""
    if data[:2] != b'\xff\xd8':
        raise ValueError('no es JPEG')
    pos, quant, tables, frame, interval = 2, {}, {}, None, 0
    while True:
        if data[pos] != 0xFF:
            raise ValueError('JPEG dañado')
        marker = data[pos + 1]
        if marker == 0xFF: pos += 1; continue
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7: pos += 2; continue
        length = data[pos + 2] << 8 | data[pos + 3]; seg = data[pos + 4:pos + 2 + length]; pos += 2 + length
        if marker == 0xDB:
            i = 0
            while i < len(seg):
                precision, tq = seg[i] >> 4, seg[i] & 15; i += 1
                if precision: quant[tq] = [seg[i + 2 * k] << 8 | seg[i + 2 * k + 1] for k in range(64)]; i += 128
                else: quant[tq] = list(seg[i:i + 64]); i += 64
        elif marker == 0xC4:
            i = 0
            while i < len(seg):
                kind, th = seg[i] >> 4, seg[i] & 15; counts = seg[i + 1:i + 17]; total = sum(counts)
                tables[kind, th] = _lut(counts, seg[i + 17:i + 17 + total]); i += 17 + total
        elif marker in (0xC0, 0xC1):
            height, width, n = seg[1] << 8 | seg[2], seg[3] << 8 | seg[4], seg[5]
            frame = [(seg[6 + 3 * k], seg[7 + 3 * k] >> 4, seg[7 + 3 * k] & 15, seg[8 + 3 * k]) for k in range(n)]
        elif 0xC2 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            raise ValueError('JPEG progresivo o sin pérdida: no soportado')
        elif marker == 0xDD:
            interval = seg[0] << 8 | seg[1]
        elif marker == 0xDA:
            scan = {seg[1 + 2 * k]: (seg[2 + 2 * k] >> 4, seg[2 + 2 * k] & 15) for k in range(seg[0])}
            break
        elif marker == 0xD9:
            raise ValueError('JPEG sin datos')
    if frame is None or set(scan) != {c[0] for c in frame}:
        raise ValueError('JPEG no soportado (barrido no entrelazado)')
    hmax = max(c[1] for c in frame); vmax = max(c[2] for c in frame)
    mcux = (width + 8 * hmax - 1) // (8 * hmax); mcuy = (height + 8 * vmax - 1) // (8 * vmax)
    comps = []
    for cid, h, v, tq in frame:
        stride = mcux * h * 8
        q = quant[tq]
        comps.append((h, v, [q[k] for k in range(64)], tables[0, scan[cid][0]], tables[1, scan[cid][1]], bytearray(stride * mcuy * v * 8), stride))
    segments = _scan_segments(data, pos); segment = 0
    seg = segments[0]; p = 0; acc = 0; nbits = 0
    preds = [0] * len(comps); total = mcux * mcuy; zz = ZIGZAG; masks = MASKS
    for mcu in range(total):
        if interval and mcu and mcu % interval == 0:  # reinicio: siguiente segmento, predicción de DC en cero
            segment += 1; seg = segments[segment]; p = 0; acc = 0; nbits = 0; preds = [0] * len(comps)
        my, mx = divmod(mcu, mcux)
        for ci, (h, v, q, dc, ac, plane, stride) in enumerate(comps):
            for by in range(v):
                for bx in range(h):
                    if nbits < 16:
                        acc = ((acc & masks[nbits]) << 24) | seg[p] << 16 | seg[p + 1] << 8 | seg[p + 2]; p += 3; nbits += 24
                    code = dc[(acc >> (nbits - 16)) & 65535]
                    if not code: raise ValueError('JPEG dañado (código DC)')
                    nbits -= code >> 8; s = code & 255
                    if s:
                        if nbits < 16:
                            acc = ((acc & masks[nbits]) << 24) | seg[p] << 16 | seg[p + 1] << 8 | seg[p + 2]; p += 3; nbits += 24
                        nbits -= s; extra = (acc >> nbits) & masks[s]
                        preds[ci] += extra if extra >> (s - 1) else extra - masks[s]
                    blk = [0] * 64; blk[0] = preds[ci] * q[0]; k = 1; sparse = True
                    while k < 64:
                        if nbits < 16:
                            acc = ((acc & masks[nbits]) << 24) | seg[p] << 16 | seg[p + 1] << 8 | seg[p + 2]; p += 3; nbits += 24
                        code = ac[(acc >> (nbits - 16)) & 65535]
                        if not code: raise ValueError('JPEG dañado (código AC)')
                        nbits -= code >> 8; rs = code & 255; s = rs & 15
                        if not s:
                            if rs == 0xF0: k += 16; continue
                            break
                        k += rs >> 4
                        if nbits < 16:
                            acc = ((acc & masks[nbits]) << 24) | seg[p] << 16 | seg[p + 1] << 8 | seg[p + 2]; p += 3; nbits += 24
                        nbits -= s; extra = (acc >> nbits) & masks[s]
                        blk[zz[k]] = (extra if extra >> (s - 1) else extra - masks[s]) * q[k]; k += 1; sparse = False
                    off = (my * v + by) * 8 * stride + (mx * h + bx) * 8
                    if sparse:  # solo DC: el bloque es de un solo tono (lo más común en estos mapas)
                        row = bytes((_clamp((blk[0] * 16384 + 65536 + (128 << 17)) >> 17),)) * 8
                        for r in range(8): plane[off + r * stride:off + r * stride + 8] = row
                    else:
                        _idct(blk, plane, off, stride)
    planes = []; sub = (hmax // comps[-1][0], vmax // comps[-1][1])
    for h, v, q, dc, ac, plane, stride in comps:
        sx, sy = hmax // h, vmax // v
        out = bytearray(width * height)
        for y in range(height):
            src = plane[(y // sy) * stride:(y // sy) * stride + stride]
            if sx == 1: out[y * width:(y + 1) * width] = src[:width]
            else: out[y * width:(y + 1) * width] = bytes(b for b in src[:(width + sx - 1) // sx] for _ in range(sx))[:width]
        planes.append(out)
    return width, height, planes, sub


def ycc(r, g, b):
    return 0.299 * r + 0.587 * g + 0.114 * b, 128 - 0.168736 * r - 0.331264 * g + 0.5 * b, 128 + 0.5 * r - 0.418688 * g - 0.081312 * b


def classify(data, palette):
    """Código de clase por píxel de una tesela JPEG de colores fijos. palette = {código: (r, g, b)}.

    En 4:2:0 el color se guarda con la mitad de resolución: cada bloque de 2 × 2 píxeles tiene un solo color promedio
    y solo la luminancia es exacta por píxel. Elegir la clase de cada píxel por el color más cercano confunde los
    bordes y los píxeles sueltos (≈ 95 % de acierto). Aquí, para cada bloque se prueban las 3 clases de luminancia
    más parecida en cada píxel (81 combinaciones) y gana la que explica la luminancia de los 4 píxeles y el color
    promedio del bloque: ≈ 99 % de acierto en pruebas con las tablas de Earth Engine (tests/test_jpeg_decode.py), unos 0.2 s por tesela."""
    width, height, planes, sub = decode_jpeg(data)
    pal = [(code, ycc(*rgb)) for code, rgb in palette.items()]
    if len(planes) == 1 or sub != (2, 2) or width % 2 or height % 2:
        Y = planes[0]; Cb, Cr = (planes[1], planes[2]) if len(planes) == 3 else (bytes(len(Y)), bytes(len(Y)))
        memo = {}; out = bytearray(width * height); gray = len(planes) == 1
        for i in range(width * height):
            key = (Y[i], Cb[i], Cr[i]); code = memo.get(key)
            if code is None:
                y, cb, cr = key
                code = memo[key] = min(pal, key=lambda p: (p[1][0] - y) ** 2 + (0 if gray else (p[1][1] - cb) ** 2 + (p[1][2] - cr) ** 2))[0]
            out[i] = code
        return out
    return _joint_python(planes, width, height, pal)


def _joint_python(planes, width, height, pal):
    Y, Cb, Cr = planes
    out = bytearray(width * height); cands = {}; memo = {}
    for y in range(256):
        ranked = sorted(pal, key=lambda p: (p[1][0] - y) ** 2)[:3]
        cands[y] = [(c, (p[0] - y) ** 2, p[1], p[2]) for c, p in ranked]
    for by in range(0, height, 2):
        for bx in range(0, width, 2):
            i0 = by * width + bx; i1 = i0 + 1; i2 = i0 + width; i3 = i2 + 1
            key = (Y[i0], Y[i1], Y[i2], Y[i3], Cb[i0], Cr[i0]); best = memo.get(key)
            if best is None:
                a, b, c, d = cands[key[0]], cands[key[1]], cands[key[2]], cands[key[3]]
                cb4, cr4 = key[4] * 4, key[5] * 4
                # Atajo: si la clase más parecida de cada píxel ya explica el color del bloque, no hace falta buscar.
                if (a[0][2] + b[0][2] + c[0][2] + d[0][2] - cb4) ** 2 + (a[0][3] + b[0][3] + c[0][3] + d[0][3] - cr4) ** 2 < 320:
                    best = (a[0][0], b[0][0], c[0][0], d[0][0])
                else:
                    bc = None
                    for ca, ea, cba, cra in a:
                        for cbb, eb, cbb2, crb in b:
                            e1 = ea + eb; s1 = cba + cbb2; r1 = cra + crb
                            for cc, ec, cbc, crc in c:
                                e2 = e1 + ec; s2 = s1 + cbc; r2 = r1 + crc
                                if bc is not None and e2 >= bc: continue
                                for cd, ed, cbd, crd in d:
                                    e = e2 + ed + ((s2 + cbd - cb4) ** 2 + (r2 + crd - cr4) ** 2) / 8
                                    if bc is None or e < bc: bc = e; best = (ca, cbb, cc, cd)
                memo[key] = best
            out[i0], out[i1], out[i2], out[i3] = best
    return out
