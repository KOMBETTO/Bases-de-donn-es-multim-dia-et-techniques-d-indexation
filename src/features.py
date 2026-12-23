import numpy as np
from PIL import Image
from db import BASE_DIR

def extract_rgb_hist_48d(rel_path: str, bins: int = 16) -> np.ndarray:
    img_path = BASE_DIR / rel_path
    with Image.open(img_path) as img:
        rgb = np.asarray(img.convert("RGB"), dtype=np.uint8)

    channels = []
    for c in range(3):
        hist, _ = np.histogram(rgb[:, :, c], bins=bins, range=(0, 256))
        hist = hist.astype(np.float32)
        s = hist.sum()
        if s > 0:
            hist /= s
        channels.append(hist)

    vec = np.concatenate(channels).astype(np.float32)
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec /= norm
    return vec
