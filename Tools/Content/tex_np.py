"""Small numpy helpers for the procedural texture makers (blood, bullet holes). Run them with Blender's Python (it ships numpy):
  blender --background --factory-startup --python Tools/Content/make_blood_textures.py"""
import os, struct, zlib
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Textures")


def write_png(name, *channels):
    """8-bit RGB PNG from 3 float arrays (0..1, row 0 = top)."""
    a = np.stack([np.clip(c, 0, 1) for c in channels], -1)
    a = (a * 255 + 0.5).astype(np.uint8)
    h, w, _ = a.shape
    raw = b"".join(b"\0" + a[y].tobytes() for y in range(h))
    chunk = lambda t, c: struct.pack(">I", len(c)) + t + c + struct.pack(">I", zlib.crc32(t + c) & 0xffffffff)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + ".png"), "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 7)) + chunk(b"IEND", b""))
    print("WROTE", name, w)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(n, cells, rng):
    """Value noise, cubic-smoothed, 0..1."""
    g = rng.random((cells + 2, cells + 2))
    t = np.linspace(0, cells, n, endpoint=False)
    i = t.astype(int); f = t - i; f = f * f * (3 - 2 * f)
    a = g[i][:, i] * (1 - f)[None, :] + g[i][:, i + 1] * f[None, :]
    b = g[i + 1][:, i] * (1 - f)[None, :] + g[i + 1][:, i + 1] * f[None, :]
    return a * (1 - f)[:, None] + b * f[:, None]


def fbm(n, cells, octaves, rng):
    s, a, t = 0, 0.5, 0
    for _ in range(octaves):
        s = s + a * noise(n, cells, rng); t += a
        a *= 0.5; cells *= 2
    return s / t


def blur(x, sigma):
    n = x.shape[0]
    f = np.fft.fftfreq(n)
    k = np.exp(-2 * (np.pi * sigma) ** 2 * f * f)
    return np.real(np.fft.ifft2(np.fft.fft2(x) * k[:, None] * k[None, :]))


def add_ball(field, x, y, r, stretch=1.0, angle=0.0, reach=3.2, value=None, vfield=None):
    """Metaball (ellipse along angle) added to the field; value: smallest value per pixel kept in vfield where it matters."""
    n = field.shape[0]
    R = r * reach * max(1.0, stretch)
    x0, x1, y0, y1 = max(0, int(x - R)), min(n, int(x + R) + 2), max(0, int(y - R)), min(n, int(y + R) + 2)
    if x0 >= x1 or y0 >= y1:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dx, dy = xx - x, yy - y
    c, s = np.cos(angle), np.sin(angle)
    u, v = (dx * c + dy * s) / stretch, -dx * s + dy * c
    d2 = (u * u + v * v) / (r * r) + 0.02
    w = np.clip(1 - d2 / (reach * reach), 0, 1)
    field[y0:y1, x0:x1] += w * w / d2
    if vfield is not None:
        near = d2 < 2.2
        sub = vfield[y0:y1, x0:x1]
        sub[near] = np.minimum(sub[near], value)
