# Maschera del tessuto mimetico per la ricolorazione delle tenute (1 = tessuto)
import numpy as np, sys
from PIL import Image, ImageFilter
C = '/opt/build/chr/'; O = '/home/user/real-strike-1v1/client/static/tex/'
for k in ('m1', 'm3', 'm4', 'f1', 'f2'):
    a = np.asarray(Image.open(C + k + '_color.png').convert('RGB').resize((1024, 1024), Image.LANCZOS).filter(ImageFilter.GaussianBlur(2.2)), np.float32) / 255; r, g, b = a[..., 0], a[..., 1], a[..., 2]; mx, mn = a.max(-1), a.min(-1); s = (mx - mn) / np.maximum(mx, .02)
    m = ((r - g) < .030) & (s < .42) & (mx > .10) & ((b - g) < .035); m[512:1024, 0:512] = False  # volto escluso
    im = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(9)).filter(ImageFilter.GaussianBlur(1.6)); im.convert('RGB').save(O + k + '_m.webp', quality=80); print(k, round(float(m.mean()), 3), end=' ')
