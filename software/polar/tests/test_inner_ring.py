"""Regression tests for small inner LEDs surrounded by bright reflected rings."""
import unittest
import cv2
import numpy as np
from polar_core.contact_angle import detect_leds


def scene(missing=None, blurred=False, outer_center=(278, 217)):
    yy, xx = np.mgrid[:440, :560]
    image = np.full(xx.shape, .13)
    expected = []
    for i in range(24):
        a = 2*np.pi*i/24+.12
        x, y = 270+54*np.cos(a), 225+58*np.sin(a)
        expected.append((x, y))
        if i != missing and not blurred:
            image += .49*np.exp(-((xx-x)**2+(yy-y)**2)/(2*1.3**2))
        ox, oy = outer_center[0]+140*np.cos(a), outer_center[1]+145*np.sin(a)
        image += .87*np.exp(-((xx-ox)**2+(yy-oy)**2)/(2*4.1**2))
    if blurred:
        radius = np.hypot((xx-270)/54, (yy-225)/58)
        image += .35*np.exp(-((radius-1)/.06)**2/2)
    return np.clip(image, 0, 1).astype(np.float32), np.array(expected)


class InnerRingTests(unittest.TestCase):
    def test_dim_small_inner_beats_bright_outer(self):
        gray, expected = scene()
        points, quality = detect_leds(gray)
        self.assertEqual(len(points), 24)
        self.assertLess(np.linalg.norm(points[:, None]-expected[None], axis=2).min(axis=1).max(), .6)
        self.assertGreater(quality['outer_threshold_detections_ignored'], 0)

    def test_inner_selection_preserves_roi_coordinates(self):
        gray, expected = scene()
        points, quality = detect_leds(gray, roi=(90, 40, 370, 370))
        self.assertLess(np.linalg.norm(points[:, None]-expected[None], axis=2).min(axis=1).max(), .6)

    def test_missing_inner_spot_never_falls_back_to_outer(self):
        gray, _ = scene(missing=7)
        with self.assertRaisesRegex(ValueError, 'smaller inner ring'):
            detect_leds(gray)

    def test_blurred_inner_annulus_never_falls_back_to_outer(self):
        gray, _ = scene(blurred=True)
        with self.assertRaisesRegex(ValueError, 'smaller inner ring'):
            detect_leds(gray)

    def test_unrelated_centers_are_not_treated_as_nested(self):
        gray, _ = scene(outer_center=(310, 225))
        with self.assertRaisesRegex(ValueError, 'Multiple LED rings'):
            detect_leds(gray)
