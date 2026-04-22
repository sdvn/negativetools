"""
Tests for apply_levels() in main.py.

Core algorithm: output = clamp((pixel - black) / (white - black)) ^ (1/gamma) * 255
"""
import sys
import os
import math
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from main import apply_levels


# ── Helpers ────────────────────────────────────────────────────────────────

def gray_image(values: list[int]) -> Image.Image:
    """Create a single-row grayscale Image from a list of pixel values."""
    arr = np.array(values, dtype=np.uint8)
    return Image.fromarray(arr.reshape(1, len(values)), mode='L')

def pixels(img: Image.Image) -> list[int]:
    return list(img.getdata())


# ── Identity ────────────────────────────────────────────────────────────────

def test_identity_passthrough():
    """black=0, white=255, gamma=1.0 → output == input."""
    values = [0, 64, 128, 192, 255]
    img = gray_image(values)
    result = pixels(apply_levels(img, black=0, white=255, gamma=1.0))
    assert result == values, f"Identity failed: {result} != {values}"


# ── Black point ─────────────────────────────────────────────────────────────

def test_black_point_clips_shadows():
    """Values <= black → 0."""
    img = gray_image([0, 50, 100, 150, 255])
    result = pixels(apply_levels(img, black=100, white=255, gamma=1.0))
    assert result[0] == 0, "Value 0 below black=100 should clip to 0"
    assert result[1] == 0, "Value 50 below black=100 should clip to 0"
    assert result[2] == 0, "Value 100 == black should clip to 0"

def test_black_point_shifts_midtones():
    """Values above black are remapped into [0,255]."""
    img = gray_image([128, 255])
    # black=0, white=128 → 128→255, 255→255 (clamped)
    result = pixels(apply_levels(img, black=0, white=128, gamma=1.0))
    assert result[0] == 255, f"128 with white=128 should map to 255, got {result[0]}"


# ── White point ─────────────────────────────────────────────────────────────

def test_white_point_clips_highlights():
    """Values >= white → 255."""
    img = gray_image([200, 230, 255])
    result = pixels(apply_levels(img, black=0, white=200, gamma=1.0))
    assert result[0] == 255, "Value == white should map to 255"
    assert result[1] == 255, "Value > white should clip to 255"
    assert result[2] == 255, "Max value above white should clip to 255"


# ── Gamma ────────────────────────────────────────────────────────────────────

def test_gamma_above_1_brightens():
    """gamma > 1.0 brightens midtones.
    Convention: exponent = 1/gamma, so gamma=2 → power=0.5 → fractional power brightens.
    e.g. 0.502^0.5 ≈ 0.708 → 180 > 128.
    """
    img = gray_image([128])
    normal = pixels(apply_levels(img, black=0, white=255, gamma=1.0))[0]
    bright = pixels(apply_levels(img, black=0, white=255, gamma=2.0))[0]
    assert bright > normal, f"gamma=2 should brighten midtone: {bright} should be > {normal}"

def test_gamma_below_1_darkens():
    """gamma < 1.0 darkens midtones.
    Convention: exponent = 1/gamma, so gamma=0.5 → power=2 → squared value darkens.
    e.g. 0.502^2 ≈ 0.252 → 64 < 128.
    """
    img = gray_image([128])
    normal = pixels(apply_levels(img, black=0, white=255, gamma=1.0))[0]
    dark   = pixels(apply_levels(img, black=0, white=255, gamma=0.5))[0]
    assert dark < normal, f"gamma=0.5 should darken midtone: {dark} should be < {normal}"

def test_gamma_mathematical_correctness():
    """Verify gamma=2: output = round(0.5^(1/2) * 255) = round(0.7071 * 255) = 180."""
    img = gray_image([128])
    result = pixels(apply_levels(img, black=0, white=255, gamma=2.0))[0]
    expected = round((128 / 255) ** (1 / 2.0) * 255)
    assert abs(result - expected) <= 1, f"gamma=2 math wrong: got {result}, expected {expected}"


# ── Edge cases ───────────────────────────────────────────────────────────────

def test_zero_span_does_not_crash():
    """black == white → span clamped to 1, should not divide by zero."""
    img = gray_image([128])
    try:
        result = pixels(apply_levels(img, black=128, white=128, gamma=1.0))
        # Any value is acceptable as long as it doesn't crash and is in [0,255]
        assert 0 <= result[0] <= 255
    except ZeroDivisionError:
        raise AssertionError("apply_levels crashed with black == white")

def test_near_zero_gamma_does_not_crash():
    """gamma very close to 0 should not crash or produce inf."""
    img = gray_image([128])
    try:
        result = pixels(apply_levels(img, black=0, white=255, gamma=0.001))
        assert 0 <= result[0] <= 255
    except (ZeroDivisionError, OverflowError, ValueError) as e:
        raise AssertionError(f"apply_levels crashed with gamma=0.001: {e}")

def test_output_always_in_range():
    """Output pixels must always be in [0, 255]."""
    img = gray_image(list(range(0, 256, 8)))
    for black, white, gamma in [
        (0, 255, 1.0),
        (50, 200, 0.5),
        (0, 100, 2.0),
        (200, 255, 1.5),
    ]:
        result = pixels(apply_levels(img, black=black, white=white, gamma=gamma))
        for v in result:
            assert 0 <= v <= 255, f"Out-of-range output {v} with black={black} white={white} gamma={gamma}"

def test_endpoints_map_correctly():
    """black maps to 0, white maps to 255 regardless of gamma."""
    for gamma in [0.5, 1.0, 2.0, 4.0]:
        img = gray_image([0, 255])
        result = pixels(apply_levels(img, black=0, white=255, gamma=gamma))
        assert result[0] == 0,   f"black=0 → 0 failed at gamma={gamma}: got {result[0]}"
        assert result[1] == 255, f"white=255 → 255 failed at gamma={gamma}: got {result[1]}"


# ── Output dimensions ────────────────────────────────────────────────────────

def test_output_size_matches_input():
    """Output image must have same dimensions as input."""
    img = gray_image([10, 20, 30, 40, 50])
    result = apply_levels(img, black=0, white=255, gamma=1.0)
    assert result.size == img.size, f"Size mismatch: {result.size} != {img.size}"

def test_output_mode_is_grayscale():
    """Output image must be mode 'L' (grayscale)."""
    img = gray_image([128])
    result = apply_levels(img, black=0, white=255, gamma=1.0)
    assert result.mode == 'L', f"Expected mode L, got {result.mode}"
