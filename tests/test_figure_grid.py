import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from pyvicar.tools.figure_grid import (
    PlaceableCanvas, PlaceableImage, PlaceableText, figure_grid, make_placeable,
)


class FigureGridTests(unittest.TestCase):
    def setUp(self):
        self.red = Image.new("RGB", (40, 20), "red")

    def test_default_scale_and_horizontal_clipping(self):
        pixels = np.arange(48, dtype=np.uint8).reshape(2, 8, 3)
        child = PlaceableImage(pixels)
        for kwargs in ({}, {"scale": None}, {"scale": (None, None)}, {"scale": (None, 1)}):
            with self.subTest(kwargs=kwargs):
                result = PlaceableCanvas(aspect_ratio=2).place(child, **kwargs).render(2)
                np.testing.assert_array_equal(result[:, :, :3], pixels[:, 2:6])
        wide = PlaceableCanvas(aspect_ratio=3).place(PlaceableImage(self.red))
        self.assertEqual(Image.fromarray(wide.render(20)).getbbox(), (10, 0, 50, 20))

    def test_width_scale_and_vertical_clipping(self):
        pixels = np.arange(48, dtype=np.uint8).reshape(8, 2, 3)
        child = PlaceableImage(pixels)
        result = PlaceableCanvas().place(child, scale=(1, None)).render(2)
        np.testing.assert_array_equal(result[:, :, :3], pixels[3:5])
        square = PlaceableCanvas().place(PlaceableImage(self.red), scale=(1, None))
        self.assertEqual(Image.fromarray(square.render(40)).getbbox(), (0, 10, 40, 30))

    def test_nested_dict(self):
        spec = {"type": "image", "config": {"image": np.array(self.red)}}
        nested = {"type": "canvas", "config": {
            "aspect_ratio": 2,
            "placeables": [{"placeable": spec, "scale": (None, None)}],
        }}
        outer = PlaceableCanvas().place(nested, scale=(0.8, None), rotate=90,
                                        anchor=(1, 1), position=(1, 1))
        pixels = outer.render(100)
        self.assertEqual(pixels.shape, (100, 100, 4))
        self.assertEqual(Image.fromarray(pixels).getbbox(), (60, 20, 100, 100))

    def test_crop_and_rotate(self):
        self.red.paste("blue", (0, 0, 20, 20))
        child = PlaceableImage(self.red)
        canvas = PlaceableCanvas().place(child, crop=(0, 0.5, 0, 1), scale=(None, 0.5))
        self.assertEqual(Image.fromarray(canvas.render(100)).getbbox(), (25, 25, 75, 75))
        self.assertEqual(tuple(canvas.render(100)[50, 50]), (0, 0, 255, 255))
        rotated = PlaceableCanvas().place(child, rotate=90).render(40)
        self.assertEqual(tuple(rotated[0, 20]), (255, 0, 0, 255))
        self.assertEqual(tuple(rotated[-1, 20]), (0, 0, 255, 255))

    def test_text_and_defaults(self):
        text = PlaceableText("Pressure", size=None, style="bold")
        self.assertEqual(text.image.getbbox(), (0, 0, *text.image.size))
        canvas = PlaceableCanvas().place(text, crop=None, scale=(None, 0.1),
                                         position=None, anchor=None, rotate=None)
        self.assertEqual(canvas.render(200).shape, (200, 200, 4))
        self.assertEqual(Image.fromarray(canvas.render(200)).getbbox()[1::2], (90, 110))

    def test_path_grid_and_legacy(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "red.png"
            self.red.save(path)
            cell = {"type": "path", "config": {"path": path}}
            self.assertEqual(make_placeable(cell).render(20).shape, (20, 40, 4))
            result = figure_grid([20, 10], [[cell, cell], [cell]], padding=1)
            self.assertEqual(result.size, (83, 33))
            self.assertEqual(result.getpixel((82, 32)), (255, 255, 255))
            sheet = figure_grid(100, [[{"path": path, "title": "Test"}]])
            self.assertEqual(sheet.size, (220, 130))

    def test_signed_scale(self):
        pixels = np.arange(18, dtype=np.uint8).reshape(2, 3, 3)
        child = PlaceableImage(pixels)
        for scale, expected in [((-1, None), pixels[:, ::-1]),
                                ((None, -1), pixels[::-1]),
                                ((-1, -1), pixels[::-1, ::-1])]:
            result = PlaceableCanvas(aspect_ratio=1.5).place(child, scale=scale).render(2)
            np.testing.assert_array_equal(result[:, :, :3], expected)
        result = PlaceableCanvas().place(child, crop=(0, 2/3, 0, 1),
                                         scale=(-1, None), rotate=90).render(2)
        np.testing.assert_array_equal(result[:, :, :3], np.rot90(pixels[:, :2][:, ::-1]))
        for bad in (0, np.inf, np.nan):
            with self.assertRaises(ValueError):
                PlaceableCanvas().place(child, scale=(bad, None))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            make_placeable({"type": "other"})
        with self.assertRaises(ValueError):
            PlaceableCanvas().place(PlaceableImage(self.red), crop=(0, 1, 0.5, 0.5))
        with self.assertRaises(ValueError):
            figure_grid([10], [[PlaceableImage(self.red)], [PlaceableImage(self.red)]])
