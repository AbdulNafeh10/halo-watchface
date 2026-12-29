# Finishes the build. Takes the newest dist/*.zab and writes dist/halo.zpk:
# previews stop installing after two days, so the date is moved out, and Zepp's
# converter muddies small icons, so the original colours are put back.
import glob, io, json, os, struct, zipfile
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

ART = 'assets/xt/'

def palette(px):   # at most 256 colours; exact whenever the picture has no more than that
    colors, index, count = np.unique(px, axis=0, return_inverse=True, return_counts=True); index = index.reshape(-1)
    if len(colors) <= 256: return colors, index
    a = colors[:, 3:] / 255; seen = np.hstack([colors[:, :3] * a, colors[:, 3:]]).astype(float)   # compare colours as the eye gets them
    keep = [int(np.argmax(count))]; far = ((seen - seen[keep[0]]) ** 2).sum(1)
    while len(keep) < 256: keep.append(int(np.argmax(far * np.sqrt(count)))); far = np.minimum(far, ((seen - seen[keep[-1]]) ** 2).sum(1))
    mid = seen[keep]
    for _ in range(12):
        near = cKDTree(mid).query(seen)[1]; total = np.bincount(near, count, 256)
        mid = np.stack([np.where(total > 0, np.bincount(near, count * seen[:, k], 256) / np.maximum(total, 1), mid[:, k]) for k in range(4)], 1)
    near = cKDTree(mid).query(seen)[1]; k = np.maximum(mid[:, 3:] / 255, 1e-6)
    return np.clip(np.hstack([mid[:, :3] / k, mid[:, 3:]]) + .5, 0, 255).astype(np.uint8), near[index]

def repaint(name, data):   # same file layout as the converter's, only better colours
    path = ART + name.removeprefix('assets/')
    if name == 'assets/icon.png' or not os.path.exists(path) or data[1] != 1 or data[2] != 1: return data
    (slots, bits), (w, h) = struct.unpack('<HB', data[5:8]), struct.unpack('<HH', data[12:16]); start = 18 + data[0]
    px = np.asarray(Image.open(path).convert('RGBA')).copy(); px[px[..., 3] == 0] = 0
    assert (slots, bits, data[16]) == (256, 32, 8) and px.shape[0] == h and px.shape[1] <= w and len(data) >= start + 1024 + w * h, name
    px = np.pad(px, ((0, 0), (0, w - px.shape[1]), (0, 0))); colors, index = palette(px.reshape(-1, 4))
    table = np.zeros((256, 4), np.uint8); table[:len(colors)] = colors
    return data[:start] + table.tobytes() + index.astype(np.uint8).tobytes() + data[start + 1024 + w * h:]

def inner(name, data):
    if name.endswith('.png'): return repaint(name, data)
    if name != 'app.json': return data
    app = json.loads(data); app['packageInfo']['expiredTime'] = 10 * 365 * 86400
    return json.dumps(app, separators=(',', ':')).encode()

def repack(data, change):
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as src, zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist(): dst.writestr(item, change(item.filename, src.read(item)))
    return out.getvalue()

if __name__ == '__main__':
    with zipfile.ZipFile(max(glob.glob('dist/*.zab'), key=os.path.getmtime)) as zab: zpk = zab.read(next(n for n in zab.namelist() if n.endswith('.zpk')))
    with open('dist/halo.zpk', 'wb') as f: f.write(repack(zpk, lambda n, d: repack(d, inner) if n.endswith('.zip') else d))
