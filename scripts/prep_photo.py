import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SRC = ROOT / "data" / "github-avatar.png"
OUT = ROOT / "data" / "source-prepped.png"


def remove_background_mask(bgr: np.ndarray) -> np.ndarray:
    """Return float32 alpha mask in [0, 1] isolating the portrait subject."""
    # 1. Prefer rembg if installed
    try:
        from rembg import remove  # type: ignore

        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        rgba = np.array(remove(Image.fromarray(rgb)))
        return rgba[:, :, 3].astype(np.float32) / 255.0
    except Exception:
        pass

    # 2. Fallback: OpenCV GrabCut tuned for head-and-shoulders portraits
    h, w = bgr.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    bgd_model = np.zeros((1, 65), np.float64)
    fgd_model = np.zeros((1, 65), np.float64)

    # Portrait bounding box covering head + shoulders to bottom edge
    rect = (int(w * 0.14), int(h * 0.05), int(w * 0.82), h - int(h * 0.05) - 1)
    cv2.grabCut(bgr, mask, rect, bgd_model, fgd_model, 6, cv2.GC_INIT_WITH_RECT)

    fg_mask = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)

    # Keep the largest connected component (the person)
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(fg_mask, connectivity=8)
    if num_labels > 1:
        largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        fg_mask = np.where(labels == largest, 255, 0).astype(np.uint8)

    # Smooth edges slightly so ASCII outline is crisp
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)
    fg_mask = cv2.GaussianBlur(fg_mask, (7, 7), 0)
    return fg_mask.astype(np.float32) / 255.0


def prep_photo(src_path: Path, out_path: Path) -> None:
    bgr = cv2.imread(str(src_path))
    if bgr is None:
        raise FileNotFoundError(f"Could not read image: {src_path}")

    alpha = remove_background_mask(bgr)

    # Boost local contrast with CLAHE on grayscale
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.4, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)

    # Subtle contrast stretch inside subject so darks are rich and highlights pop
    subject_pixels = enhanced[alpha > 0.5]
    if subject_pixels.size > 0:
        lo, hi = np.percentile(subject_pixels, [4, 96])
        if hi > lo:
            stretched = np.clip((enhanced.astype(np.float32) - lo) * (230.0 / (hi - lo)), 0, 235)
        else:
            stretched = enhanced.astype(np.float32)
    else:
        stretched = enhanced.astype(np.float32)

    # Composite subject onto pure white (255 -> space in ASCII ramp)
    composited = (stretched * alpha + 255.0 * (1.0 - alpha)).clip(0, 255).astype(np.uint8)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), composited)
    print(f"Wrote {out_path} ({composited.shape[1]}x{composited.shape[0]})")


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SRC
    prep_photo(src, OUT)


if __name__ == "__main__":
    main()
