"""Photo enhancement: deskew, glare reduction, screen fix, square crop, PDF export."""

from __future__ import annotations

import math
from pathlib import Path

import cv2
import fitz
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "images"
OUT_IMAGES = ROOT / "images_corrected"
MANUAL_PDF = Path(
    r"c:\Users\kbs24\Downloads\정전 시 Power off manual(truebeam, halcyon) 260522.pdf"
)
MANUAL_PDF_OUT = Path(
    r"c:\Users\kbs24\Downloads\정전 시 Power off manual(truebeam, halcyon) 260522_보정.pdf"
)
PROFILE_PDF_OUT = ROOT / "김병수_추억사진_보정.pdf"

PROFILE_FILES = [
    "profile-subway.png",
    "profile-elevator.png",
    "memory-college.png",
    "memory-valley.png",
    "memory-meal.png",
    "memory-golf.png",
]

# golf image stored sideways
ROTATE_90_CW = {"memory-golf.png"}


def to_cv(img: Image.Image) -> np.ndarray:
    arr = np.array(img.convert("RGB"))
    return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)


def from_cv(bgr: np.ndarray) -> Image.Image:
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb)


def rotate_if_needed(bgr: np.ndarray, name: str) -> np.ndarray:
    if name in ROTATE_90_CW:
        return cv2.rotate(bgr, cv2.ROTATE_90_CLOCKWISE)
    h, w = bgr.shape[:2]
    if h > w * 1.25 and name.startswith("memory-golf"):
        return cv2.rotate(bgr, cv2.ROTATE_90_CLOCKWISE)
    return bgr


def deskew(bgr: np.ndarray, max_angle: float = 8.0) -> np.ndarray:
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(gray, 50, 150)
    lines = cv2.HoughLinesP(
        edges, 1, np.pi / 180, threshold=80, minLineLength=min(gray.shape) // 4, maxLineGap=20
    )
    if lines is None or len(lines) < 3:
        return bgr
    angles = []
    for line in lines[:40]:
        x1, y1, x2, y2 = line[0]
        if x2 - x1 == 0:
            continue
        ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
        if abs(ang) < max_angle:
            angles.append(ang)
    if not angles:
        return bgr
    median = float(np.median(angles))
    if abs(median) < 0.3:
        return bgr
    h, w = bgr.shape[:2]
    center = (w // 2, h // 2)
    m = cv2.getRotationMatrix2D(center, median, 1.0)
    return cv2.warpAffine(
        bgr, m, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
    )


def reduce_glare(bgr: np.ndarray) -> np.ndarray:
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l2 = clahe.apply(l)
    bright = (l > 220).astype(np.uint8) * 255
    bright = cv2.GaussianBlur(bright, (21, 21), 0)
    mask = bright.astype(np.float32) / 255.0
    l_blend = (l.astype(np.float32) * (1 - mask * 0.55) + l2.astype(np.float32) * (mask * 0.55)).astype(
        np.uint8
    )
    merged = cv2.merge([l_blend, a, b])
    return cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)


def fix_screen_artifacts(bgr: np.ndarray) -> np.ndarray:
    smooth = cv2.bilateralFilter(bgr, 9, 75, 75)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    # moire-ish high frequency on flat UI areas
    blur = cv2.GaussianBlur(gray, (0, 0), 2.5)
    high = cv2.subtract(gray, blur)
    mask = cv2.threshold(cv2.absdiff(high, 0), 12, 255, cv2.THRESH_BINARY)[1]
    mask = cv2.GaussianBlur(mask, (15, 15), 0)
    mask3 = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR).astype(np.float32) / 255.0
    out = smooth.astype(np.float32) * mask3 + bgr.astype(np.float32) * (1 - mask3 * 0.4)
    return np.clip(out, 0, 255).astype(np.uint8)


def smart_square_crop(bgr: np.ndarray) -> np.ndarray:
    h, w = bgr.shape[:2]
    side = min(h, w)
    # trim 2% edges to remove skew leftovers
    margin_x = int(w * 0.02)
    margin_y = int(h * 0.02)
    cropped = bgr[margin_y : h - margin_y, margin_x : w - margin_x]
    ch, cw = cropped.shape[:2]
    side = min(ch, cw)
    y0 = (ch - side) // 2
    x0 = (cw - side) // 2
    square = cropped[y0 : y0 + side, x0 : x0 + side]
    return cv2.resize(square, (1200, 1200), interpolation=cv2.INTER_LANCZOS4)


def smart_rect_crop(bgr: np.ndarray) -> np.ndarray:
    """Keep aspect for manual screenshots; trim and upscale."""
    h, w = bgr.shape[:2]
    margin_x = int(w * 0.015)
    margin_y = int(h * 0.015)
    cropped = bgr[margin_y : h - margin_y, margin_x : w - margin_x]
    ch, cw = cropped.shape[:2]
    scale = 1600 / max(ch, cw)
    if scale > 1.0:
        cropped = cv2.resize(
            cropped,
            (int(cw * scale), int(ch * scale)),
            interpolation=cv2.INTER_LANCZOS4,
        )
    return cropped


def enhance_profile(name: str, bgr: np.ndarray) -> np.ndarray:
    bgr = rotate_if_needed(bgr, name)
    bgr = deskew(bgr)
    bgr = reduce_glare(bgr)
    bgr = fix_screen_artifacts(bgr)
    return smart_square_crop(bgr)


def enhance_manual_screenshot(bgr: np.ndarray) -> np.ndarray:
    bgr = deskew(bgr, max_angle=5.0)
    bgr = reduce_glare(bgr)
    bgr = fix_screen_artifacts(bgr)
    return smart_rect_crop(bgr)


def enhance_page_render(bgr: np.ndarray) -> np.ndarray:
    bgr = deskew(bgr, max_angle=3.0)
    bgr = reduce_glare(bgr)
    bgr = fix_screen_artifacts(bgr)
    return bgr


def save_cv(path: Path, bgr: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    Image.fromarray(rgb).save(path, quality=92, optimize=True)


def images_to_pdf(paths: list[Path], out_pdf: Path, page_size: tuple[int, int] | None = None) -> None:
    pages: list[Image.Image] = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        if page_size:
            im = im.resize(page_size, Image.LANCZOS)
        pages.append(im)
    if not pages:
        return
    first, rest = pages[0], pages[1:]
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    first.save(out_pdf, save_all=rest, resolution=150.0)


def process_profile_images() -> list[Path]:
    OUT_IMAGES.mkdir(parents=True, exist_ok=True)
    saved = []
    for name in PROFILE_FILES:
        src = IMAGES / name
        if not src.exists():
            print("skip missing", src)
            continue
        pil = Image.open(src)
        bgr = to_cv(pil)
        out = enhance_profile(name, bgr)
        out_path = OUT_IMAGES / name
        save_cv(out_path, out)
        # overwrite website images
        save_cv(IMAGES / name, out)
        saved.append(out_path)
        print("profile ok", name)
    return saved


def rebuild_manual_pdf() -> None:
    doc = fitz.open(MANUAL_PDF)
    new_doc = fitz.open()
    zoom = fitz.Matrix(2, 2)
    for i in range(doc.page_count):
        page = doc.load_page(i)
        pix = page.get_pixmap(matrix=zoom, alpha=False)
        img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
        if pix.n == 4:
            img = cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)
        else:
            img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        img = enhance_page_render(img)
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        pil = Image.fromarray(rgb)
        bio = Path(ROOT / "scripts" / f"_page_{i}.jpg")
        pil.save(bio, quality=88, optimize=True)
        rect = fitz.Rect(0, 0, pil.width, pil.height)
        new_page = new_doc.new_page(width=pil.width, height=pil.height)
        new_page.insert_image(rect, filename=str(bio))
        bio.unlink(missing_ok=True)
        print("manual page", i + 1, "/", doc.page_count)
    new_doc.save(MANUAL_PDF_OUT, deflate=True, garbage=4)
    new_doc.close()
    doc.close()
    print("saved manual", MANUAL_PDF_OUT)


def main() -> None:
    profile_paths = process_profile_images()
    if profile_paths:
        images_to_pdf(profile_paths, PROFILE_PDF_OUT)
        print("saved profile pdf", PROFILE_PDF_OUT)
    rebuild_manual_pdf()


if __name__ == "__main__":
    main()
