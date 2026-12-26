"""Image preparation for small-text OCR, matching Lite 0.2 Picture.cs."""

import os


_SCALES = {"original": 1, "standard": 3, "sharp": 4, "large": 2, "light": 4}
_RIM = 32
_MAX_PIXELS = 16_000_000
_MAX_SIDE = 10_000
TARGETS = ("windows", "rapidocr", "paddleocr", "tesseract", "other")


def preferred_mode(engine):
    """Return the starting preset for a target, without contacting the reader."""
    if engine not in TARGETS:
        raise ValueError("Unknown OCR target: " + str(engine))
    return "light" if engine == "tesseract" else "standard"


def _check_size(width, height):
    if (type(width) is not int or type(height) is not int or min(width, height) < 1
            or max(width, height) > 16_384 or width * height > _MAX_PIXELS):
        raise ValueError("Crop the image first (16 megapixels and 16384 pixels per side maximum).")


def resolve_mode(size, engine="other", mode="auto", *, max_side=None, fallback=False):
    """Choose a preset before allocation. Auto never runs OCR or changes settings.

    Explicit modes are strict unless fallback is requested by the desktop UI.
    The original remains exportable even when the reader itself requires a crop.
    """
    width, height = size
    _check_size(width, height)
    preferred = preferred_mode(engine)
    if max_side is not None and (type(max_side) is not int or max_side < 1):
        raise ValueError("max_side must be a positive integer.")
    limit = min(max_side or _MAX_SIDE, _MAX_SIDE)
    if mode == "auto":
        mode = preferred
        fallback = True
        # The tested PaddleOCR mobile reader resizes long edges above 4000 px.
        if engine == "paddleocr":
            limit = min(limit, 4000)
    if mode not in _SCALES:
        raise ValueError(f"Unknown enhancement mode: {mode!r}")
    while mode != "original":
        scale = _SCALES[mode]
        w, h = width * scale + 2 * _RIM, height * scale + 2 * _RIM
        if max(w, h) <= limit and w * h <= _MAX_PIXELS:
            return mode
        if not fallback:
            raise ValueError("Image too large. Choose a smaller scale or crop.")
        mode = {4: "standard", 3: "large", 2: "original"}[scale]
    return "original"


def _rgb(image):
    from PIL import Image

    _check_size(*image.size)
    if image.mode.startswith("I;16") or (image.mode == "I" and image.format == "PNG"):
        # Older Pillow versions decode 16-bit PNG as I. Direct RGB conversion
        # clips all values above 255 instead of preserving the grayscale range.
        import numpy as np

        samples = np.asarray(image)
        levels = ((np.arange(65_536, dtype=np.int32) + 128) // 257).astype(np.uint8)
        pixels = levels[samples]
        if "transparency" in image.info:
            pixels[samples == image.info["transparency"]] = 255
        result = Image.fromarray(pixels).convert("RGB")
    elif "A" in image.getbands() or "transparency" in image.info:
        rgba = image.convert("RGBA")
        result = Image.new("RGB", image.size, "white")
        result.paste(rgba, mask=rgba.getchannel("A"))
    else:
        result = image.convert("RGB")
    # Do not carry source EXIF, color profiles or transparency into OCR exports.
    result.info.clear()
    return result


def load_image(path_or_pil):
    """Read the first frame of a file or copy a Pillow image onto opaque white."""
    from PIL import Image

    if isinstance(path_or_pil, Image.Image):
        return _rgb(path_or_pil)
    with open(path_or_pil, "rb") as stream:
        if os.fstat(stream.fileno()).st_size > 64_000_000:
            raise ValueError("File exceeds 64 MB.")
        try:
            with Image.open(stream) as image:
                return _rgb(image)
        except Image.DecompressionBombError as exc:
            raise ValueError("Crop the image first (16 megapixels maximum).") from exc


def _axis(length, scale):
    """Four cubic taps at pixel centers, replicating the nearest edge pixel."""
    import numpy as np

    pos = (np.arange(length * scale) + 0.5) / scale - 0.5
    indices = np.floor(pos).astype(np.intp) + np.arange(-1, 3)[:, None]
    t = np.abs(indices - pos)
    weights = np.where(
        t <= 1,
        1 + t * t * (1.25 * t - 2.25),
        -0.75 * (t - 1) * (t - 2) * (t - 2),
    )
    return indices.clip(0, length - 1), weights.astype(np.float32)


def _interpolate(data, indices, weights, axis):
    # Preserve single-precision products and left-to-right addition in both passes.
    values = data.take(indices[0], axis=axis) * weights[0]
    for tap in range(1, 4):
        values += data.take(indices[tap], axis=axis) * weights[tap]
    return values


def _binomial(data):
    """Apply the five-tap blur along the first axis, rounding after each pass."""
    return (data[:-4] + data[4:] + 4 * (data[1:-3] + data[3:-1]) + 6 * data[2:-2] + 8) >> 4


def _detail(tile, mode):
    import numpy as np

    if mode == "sharp":
        # The four-neighbor mask skips the outermost pixel on all four sides.
        src = tile.astype(np.int16)
        neighbors = src[:-2, 1:-1] + src[2:, 1:-1] + src[1:-1, :-2] + src[1:-1, 2:]
        sharp = (20 * src[1:-1, 1:-1] - 3 * neighbors + 4) >> 3
        tile[1:-1, 1:-1] = sharp.clip(0, 255)
    elif mode == "light":
        # The horizontal pass samples the white rim. The vertical pass skips
        # the first and last two rows of the enlarged image.
        padded = np.pad(tile, ((0, 0), (2, 2), (0, 0)), constant_values=255)
        horizontal = _binomial(padded.astype(np.int16).swapaxes(0, 1)).swapaxes(0, 1)
        center = tile[2:-2]
        diff = center - _binomial(horizontal)
        diff[np.abs(diff) <= 2] = 0
        center[:] = (center + diff).clip(0, 255)


def enhance(img, mode="auto", *, engine="other", max_side=None):
    """Prepare RGB pixels using a target preset or an explicit Lite mode."""
    image = load_image(img)
    mode = resolve_mode(image.size, engine, mode, max_side=max_side)
    scale = _SCALES[mode]
    if scale == 1:
        return image
    width, height = image.width * scale, image.height * scale
    out_width, out_height = width + 2 * _RIM, height + 2 * _RIM

    import numpy as np
    from PIL import Image

    x, wx = _axis(image.width, scale)
    y, wy = _axis(image.height, scale)
    source = np.asarray(image)
    result = Image.new("RGB", (out_width, out_height), "white")
    # Bound temporary arrays even near 16 MP. Overlap by the filter radius so
    # that sharpening sees the same neighbors across strip boundaries.
    rows = max(1, 160_000 // width)
    radius = {"sharp": 1, "light": 2}.get(mode, 0)
    for start in range(0, height, rows):
        stop = min(start + rows, height)
        first, last = max(0, start - radius), min(height, stop + radius)
        indices = y[:, first:last]
        top, bottom = indices[0, 0], indices[-1, -1] + 1
        horizontal = _interpolate(source[top:bottom], x, wx[:, :, None], 1)
        values = _interpolate(horizontal, indices - top, wy[:, first:last, None, None], 0)
        # C# Clip adds 0.5 in double precision, then truncates.
        tile = np.add(values.clip(0, 255), 0.5, dtype=np.float64).astype(np.uint8)
        _detail(tile, mode)
        result.paste(Image.fromarray(tile[start - first : stop - first]), (_RIM, start + _RIM))
    return result


def save_png(img, path):
    """Write an opaque 96 dpi PNG. An existing destination raises FileExistsError."""
    image = load_image(img)
    with open(path, "xb") as stream:
        image.save(stream, format="PNG", dpi=(96, 96))
