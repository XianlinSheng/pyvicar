"""Nested, height-driven figure composition. Coordinates start at top left."""

from abc import ABC, abstractmethod
from numbers import Integral
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _size(value):
    if not isinstance(value, Integral) or value < 1:
        raise ValueError("Expected a positive integer pixel dimension")
    return int(value)


def _default(value, fallback):
    return fallback if value is None else value


class Placeable(ABC):
    """Render a height in pixels to a uint8 RGBA array, shaped (H, W, 4)."""

    @abstractmethod
    def render(self, height):
        ...

    def _source(self, height):
        """Allow raster children to supply native pixels before cropping."""
        return Image.fromarray(self.render(height))


class PlaceableImage(Placeable):
    def __init__(self, image):
        self.image = image if isinstance(image, Image.Image) else Image.fromarray(image)

    def _source(self, height):
        return self.image

    def render(self, height):
        height = _size(height)
        im = self._source(height)
        width = max(1, round(im.width * height / im.height))
        return np.asarray(im.convert("RGBA").resize((width, height), Image.Resampling.LANCZOS))


class PlaceablePath(PlaceableImage):
    def __init__(self, path):
        self.path = Path(path)

    def _source(self, height):
        with Image.open(self.path) as image:
            return image.convert("RGBA")


class PlaceableText(PlaceableImage):
    """Size controls rasterization detail. The parent sets the visible dimensions."""

    def __init__(self, text, font=None, size=None, style=None, color=None):
        from matplotlib.font_manager import FontProperties, findfont

        if font and Path(font).is_file():
            path = str(font)
        else:
            props = FontProperties(family=_default(font, "DejaVu Serif"),
                                   weight="bold" if style == "bold" else "normal",
                                   style="normal" if style in (None, "bold") else style)
            path = findfont(props)
        face = ImageFont.truetype(path, _size(_default(size, 128)))
        left, top, right, bottom = face.getbbox(text)
        im = Image.new("RGBA", (right - left, bottom - top))
        ImageDraw.Draw(im).text((-left, -top), text, font=face, fill=_default(color, "black"))
        bounds = im.getbbox()
        if bounds is None:
            raise ValueError("Text must contain visible characters")
        self.image = im.crop(bounds)


class PlaceableCanvas(Placeable):
    """Layer children in list order on a canvas with aspect_ratio = width / height.

    crop = (left, right, top, bottom) in child fractions. scale = (width, height)
    in parent fractions before counterclockwise rotation in degrees. One None
    preserves the cropped aspect ratio. Omitted scale, None and (None, None)
    all mean (None, 1), filling the height. Use (1, None) to fill the width
    or (1, 1) to stretch. The canvas clips overflow. Negative width or
    height mirrors that axis after cropping and before rotation. For example,
    (-1, None) mirrors at full parent width. anchor on the rotated
    bounding box meets position on the canvas. Both default to the center.
    """

    def __init__(self, placeables=None, aspect_ratio=None, background=None):
        self.aspect_ratio = _default(aspect_ratio, 1)
        if not np.isfinite(self.aspect_ratio) or self.aspect_ratio <= 0:
            raise ValueError("aspect_ratio must be positive")
        self.background = _default(background, (0, 0, 0, 0))
        self.layers = []
        for layer in _default(placeables, []):
            self.place(**layer)

    def place(self, placeable, crop=None, scale=None, rotate=None, anchor=None, position=None):
        left, right, top, bottom = _default(crop, (0, 1, 0, 1))
        if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
            raise ValueError(f"Invalid crop {crop}")
        w, h = _default(scale, (None, None))
        if w is None and h is None:
            h = 1
        if any(v is not None and (not np.isfinite(v) or v == 0) for v in (w, h)):
            raise ValueError(f"Invalid scale {scale}")
        self.layers.append((make_placeable(placeable), (left, right, top, bottom),
                            (w, h), _default(rotate, 0), _default(anchor, (0.5, 0.5)),
                            _default(position, (0.5, 0.5))))
        return self

    def render(self, height):
        height = _size(height)
        width = max(1, round(self.aspect_ratio * height))
        canvas = Image.new("RGBA", (width, height), self.background)
        for child, crop, scale, angle, anchor, position in self.layers:
            left, right, top, bottom = crop
            w, h = scale
            flip_x = w is not None and w < 0
            flip_y = h is not None and h < 0
            if flip_x:
                w = -w
            if flip_y:
                h = -h
            if h is not None:
                target = h * height / (bottom - top)
            else:
                target = w * width / (right - left) / getattr(child, "aspect_ratio", 1)
            im = child._source(max(1, round(target)))
            im = im.crop((round(left * im.width), round(top * im.height),
                          round(right * im.width), round(bottom * im.height)))
            if not im.width or not im.height:
                raise ValueError("Crop is smaller than one pixel")
            im = im.convert("RGBA")
            tw = w * width if w else h * height * im.width / im.height
            th = h * height if h else w * width * im.height / im.width
            im = im.resize((max(1, round(tw)), max(1, round(th))), Image.Resampling.LANCZOS)
            if flip_x:
                im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if flip_y:
                im = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            if angle:
                im = im.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
            x = round(position[0] * width - anchor[0] * im.width)
            y = round(position[1] * height - anchor[1] * im.height)
            canvas.alpha_composite(im, (x, y))
        return np.asarray(canvas)


def make_placeable(spec):
    """Accept an existing object or {'type': 'path'|'image'|'text'|'canvas', 'config': {...}}."""
    if isinstance(spec, Placeable):
        return spec
    kinds = {"path": PlaceablePath, "image": PlaceableImage,
             "text": PlaceableText, "canvas": PlaceableCanvas}
    kind = spec["type"]
    if kind not in kinds:
        raise ValueError(f"Unknown placeable type {kind!r}")
    return kinds[kind](**_default(spec.get("config"), {}))


def figure_grid(row_height, rows, output=None, padding=None):
    """Render rows of placeable configs with a common height or one height per row.

    Cells are centered in their column. Typed grids default to zero padding.
    Original path/title contact sheets retain their titles, borders and spacing.
    """
    if not rows or not all(rows):
        raise ValueError("Expected nonempty rows")
    if all(isinstance(item, dict) and "type" not in item and "title" in item
           for row in rows for item in row):
        return _contact_sheet(row_height, rows, output, _default(padding, 10))
    heights = [row_height] * len(rows) if isinstance(row_height, Integral) else list(row_height)
    if len(heights) != len(rows):
        raise ValueError("Supply one height per row")
    pad = _default(padding, 0)
    if not isinstance(pad, Integral) or pad < 0:
        raise ValueError("padding must be a nonnegative integer")
    images = [[Image.fromarray(make_placeable(cell).render(_size(h))) for cell in row]
              for h, row in zip(heights, rows)]
    widths = [max(row[j].width for row in images if j < len(row))
              for j in range(max(map(len, rows)))]
    canvas = Image.new("RGB", (sum(widths) + pad * (len(widths) + 1),
                               sum(heights) + pad * (len(rows) + 1)), "white")
    y = pad
    for h, row in zip(heights, images):
        x = pad
        for w, im in zip(widths, row):
            canvas.paste(im, (x + (w - im.width) // 2, y), im)
            x += w + pad
        y += h + pad
    if output is not None:
        canvas.save(output)
    return canvas


def _contact_sheet(
    row_height: int,
    rows: list[list[dict]],
    output: str | None = None,
    padding: int = 10,
):
    title_height = int(row_height * 0.1)
    font = ImageFont.load_default(size=int(row_height * 0.05))

    loaded = []
    for row in rows:
        loaded_row = []
        for item in row:
            im = Image.open(item["path"]).convert("RGB")

            # Resize to the specified image height
            width = round(im.width * row_height / im.height)
            im = im.resize((width, row_height), Image.Resampling.LANCZOS)

            loaded_row.append((im, item["title"]))
        loaded.append(loaded_row)

    # Determine column widths
    ncols = max(len(row) for row in loaded)
    col_widths = [
        max(
            (im.width for row in loaded for j, (im, _) in enumerate(row) if j == col),
            default=0,
        )
        for col in range(ncols)
    ]

    # Canvas dimensions
    row_total_height = row_height + title_height
    total_width = sum(col_widths) + padding * (ncols + 1)
    total_height = len(rows) * row_total_height + padding * (len(rows) + 1)

    canvas = Image.new("RGB", (total_width, total_height), "white")
    draw = ImageDraw.Draw(canvas)

    for i, row in enumerate(loaded):
        y = padding + i * (row_total_height + padding)

        for j, (im, title) in enumerate(row):
            x = padding + sum(col_widths[:j]) + padding * j

            # Center image within column
            ix = x + (col_widths[j] - im.width) // 2
            canvas.paste(im, (ix, y))

            # Outline around the entire subplot
            draw.rectangle(
                [(x, y), (x + col_widths[j], y + row_total_height)],
                outline="black",
                width=max(1, int(row_height * 0.005)),
            )

            # Title at top
            bbox = font.getbbox(title)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            tx = x + (col_widths[j] - tw) // 2
            ty = y + (title_height - th) // 2 - bbox[1]
            draw.text((tx, ty), title, fill="black", font=font)

    if output is not None:
        canvas.save(output)

    return canvas
