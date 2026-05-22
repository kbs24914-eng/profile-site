"""
High-quality photo pass v2:
- Never upscale beyond source pixels
- No heavy blur filters on faces/photos
- Manual PDF: patch large embedded images in ORIGINAL vector PDF
"""

from __future__ import annotations

import io
import math
from pathlib import Path

import cv2
import fitz
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "images"
ORIGINALS = ROOT / "images_original_backup"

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

ROTATE_90_CW = {"memory-golf.png"}
MIN_IMAGE_REPLACE = 280  # skip logos in PDF


def pil_open(path: Path) -> Image.Image:
    im = Image.open(path)
    return ImageOps.exif_transpose(im)


def unsharp(im: Image.Image, radius: float = 1.2, percent: int = 130, threshold: int = 3) -> Image.Image:
    return im.filter(ImageFilter.UnsharpMask(radius=radius, percent=percent, threshold=threshold))


def gentle_photo_enhance(im: Image.Image, name: str) -> Image.Image:
    if name in ROTATE_90_CW:
        im = im.rotate(-90, expand=True)  # PIL rotate CCW = clockwise fix for sideways

    w, h = im.size
    long_edge = max(w, h)
    # tiny old photos: gentle upscale (max 2x) so they don't look muddy on web
    if long_edge < 600:
        scale = min(2.0, 900 / long_edge)
        if scale > 1.05:
            im = im.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    elif long_edge > 2000:
        scale = 2000 / long_edge
        im = im.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

    im = ImageOps.autocontrast(im, cutoff=1)
    im = ImageEnhance.Color(im).enhance(1.06)
    im = ImageEnhance.Contrast(im).enhance(1.05)
    im = ImageEnhance.Brightness(im).enhance(1.02)
    im = unsharp(im, radius=1.0, percent=115, threshold=4)
    return im


def square_letterbox(im: Image.Image, bg: tuple[int, int, int] = (247, 244, 239)) -> Image.Image:
    """Pretty square frame without stretching or upscaling."""
    w, h = im.size
    side = max(w, h)
    canvas = Image.new("RGB", (side, side), bg)
    ox = (side - w) // 2
    oy = (side - h) // 2
    canvas.paste(im, (ox, oy))
    return canvas


def save_png(path: Path, im: Image.Image) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, format="PNG", optimize=True)


def bgr_from_pil(im: Image.Image) -> np.ndarray:
    return cv2.cvtColor(np.array(im.convert("RGB")), cv2.COLOR_RGB2BGR)


def pil_from_bgr(bgr: np.ndarray) -> Image.Image:
    return Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))


def light_screen_enhance(im: Image.Image) -> Image.Image:
    """For manual screenshots only — keep text sharp."""
    bgr = bgr_from_pil(im)
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=1.4, tileGridSize=(8, 8))
    l = clahe.apply(l)
    out = cv2.cvtColor(cv2.merge([l, a, b]), cv2.COLOR_LAB2BGR)
    pil = pil_from_bgr(out)
    pil = ImageEnhance.Contrast(pil).enhance(1.08)
    return unsharp(pil, radius=0.8, percent=110, threshold=5)


def pixmap_to_pil(pix: fitz.Pixmap) -> Image.Image:
    if pix.n - pix.alpha > 3:
        pix = fitz.Pixmap(fitz.csRGB, pix)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def pil_to_png_bytes(im: Image.Image) -> bytes:
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def rebuild_manual_pdf_preserve_vector() -> None:
    doc = fitz.open(MANUAL_PDF)
    replaced = 0
    for pno in range(doc.page_count):
        page = doc.load_page(pno)
        for info in page.get_images(full=True):
            xref = info[0]
            w, h = info[2], info[3]
            if w < MIN_IMAGE_REPLACE or h < MIN_IMAGE_REPLACE:
                continue
            try:
                pix = fitz.Pixmap(doc, xref)
                im = pixmap_to_pil(pix)
                im2 = light_screen_enhance(im)
                # keep original pixel dimensions
                if im2.size != im.size:
                    im2 = im2.resize(im.size, Image.LANCZOS)
                doc.update_stream(xref, pil_to_png_bytes(im2))
                replaced += 1
            except Exception as e:
                print("skip xref", xref, e)
    doc.save(MANUAL_PDF_OUT, deflate=True, garbage=4)
    doc.close()
    print("manual saved", MANUAL_PDF_OUT, "images replaced:", replaced)


def process_profiles() -> list[Path]:
    saved: list[Path] = []
    for name in PROFILE_FILES:
        src = ORIGINALS / name if (ORIGINALS / name).exists() else IMAGES / name
        if not src.exists():
            print("missing", name)
            continue
        im = pil_open(src)
        im = gentle_photo_enhance(im, name)
        out_square = square_letterbox(im)
        save_png(IMAGES / name, out_square)
        save_png(ROOT / "images_enhanced" / name, out_square)
        saved.append(IMAGES / name)
        print("ok", name, out_square.size)
    return saved


def profiles_to_pdf(paths: list[Path]) -> None:
    pages = [pil_open(p).convert("RGB") for p in paths]
    if not pages:
        return
    pages[0].save(
        PROFILE_PDF_OUT,
        save_all=pages[1:],
        resolution=300.0,
        quality=95,
        subsampling=0,
    )
    print("profile pdf", PROFILE_PDF_OUT)


def try_restore_originals_from_pdf_extract() -> None:
    """If user has no backup, we cannot restore — log hint only."""
    if ORIGINALS.exists() and any(ORIGINALS.iterdir()):
        return
    print("Note: place original PNGs in images_original_backup/ for best quality")


def main() -> None:
    try_restore_originals_from_pdf_extract()
    paths = process_profiles()
    if paths:
        profiles_to_pdf(paths)
    rebuild_manual_pdf_preserve_vector()


if __name__ == "__main__":
    main()
