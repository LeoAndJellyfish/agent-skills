"""Render a white logo–wordmark–logo outro from two transparent images."""

import argparse
from bisect import bisect_right
from fractions import Fraction
from functools import lru_cache
from math import floor, isfinite
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageChops


MARK_IN = ((1.125, 0), (1.25, .085), (1.57, .38), (1.97, .70), (2.17, .86), (2.375, 1))
OPEN_MARK = ((3.40, 0), (3.50, .12), (3.57, .304), (3.70, .696),
             (3.84, .884), (4.00, .978), (4.17, 1))
CLOSE_MARK = ((5.20, 0), (5.36, .12), (5.57, .37), (5.70, .59),
              (5.87, .84), (6.00, .963), (6.125, 1))
OPEN_WORD = ((3.50, 0), (3.57, .20), (3.70, .66), (3.84, .90), (3.99, .987), (4.17, 1))
CLOSE_WORD = ((5.20, 0), (5.33, .13), (5.52, .37), (5.67, .67), (5.84, .94), (5.96, 1))
WORD_IN = ((3.45, 0), (3.50, .09), (3.60, .27), (3.78, .57), (4.00, .88), (4.17, 1))
WORD_OUT = ((5.20, 0), (5.56, .28), (5.78, .62), (5.96, 1))
SETTLED = CLOSE_MARK[-1][0]


def curve(time, keys):
    """Interpolate monotone keyframes with continuous velocity and flat ends."""
    i = bisect_right(keys, (time, float("inf"))) - 1
    if i < 0:
        return keys[0][1]
    if i == len(keys) - 1:
        return keys[-1][1]

    def slope(j):
        xa, ya = keys[j]
        xb, yb = keys[j + 1]
        return (yb - ya) / (xb - xa)

    def tangent(j):
        if j in (0, len(keys) - 1):
            return 0
        before, after = slope(j - 1), slope(j)
        return 2 * before * after / (before + after) if before * after > 0 else 0

    x0, y0 = keys[i]
    x1, y1 = keys[i + 1]
    duration = x1 - x0
    t = (time - x0) / duration
    m0, m1 = duration * tangent(i), duration * tangent(i + 1)
    return y0 + t * (m0 + t * (3 * (y1 - y0) - 2 * m0 - m1
                               + t * (2 * (y0 - y1) + m0 + m1)))


def artwork(path, limits):
    with Image.open(path) as source:
        image = source.convert("RGBA")
    alpha = image.getchannel("A")
    bounds = alpha.getbbox()
    if bounds is None or alpha.getextrema()[0] == 255:
        raise ValueError(f"{path.name}: provide artwork with transparent background and visible ink.")
    cropped = image.crop(bounds)
    scale = min(limits[0] / cropped.width, limits[1] / cropped.height)
    size = tuple(max(1, round(dimension * scale)) for dimension in cropped.size)
    return cropped.resize(size, Image.Resampling.LANCZOS)


def place(canvas, asset, left, opacity, gate=None):
    x = floor(left)
    shift = left - x
    layer = asset.transform(
        (asset.width + 1, asset.height), Image.Transform.AFFINE,
        (1, 0, -shift, 0, 1, 0), Image.Resampling.BICUBIC,
    )
    alpha = layer.getchannel("A").point(lambda value: round(value * opacity))
    if gate is not None:
        feather = max(1, canvas.width / 150)
        edge = Image.new("L", (layer.width, 1))
        edge.putdata([round(255 * min(1, max(0, (x + col - gate + feather) / feather)))
                      for col in range(layer.width)])
        alpha = ImageChops.multiply(alpha, edge.resize(layer.size, Image.Resampling.NEAREST))
    layer.putalpha(alpha)
    canvas.alpha_composite(layer, (x, (canvas.height - layer.height) // 2))


def make_frames(size, logo, wordmark):
    width, height = size
    mark = artwork(logo, (width * .26, height * .25))
    word = artwork(wordmark, (width * .48, height * .15))
    gap = width * .0145

    @lru_cache(maxsize=3)
    def draw(t):
        canvas = Image.new("RGBA", size, "white")
        opacity = curve(t, MARK_IN)
        if opacity > 0:
            movement = curve(t, OPEN_MARK) * (1 - curve(t, CLOSE_MARK))
            left = (width - mark.width) / 2 - (word.width + gap) * movement / 2
            depth = curve(t, OPEN_WORD) * (1 - curve(t, CLOSE_WORD))
            if depth > 0:
                gate = left + mark.width + gap
                word_left = gate - (word.width + width / 150) * (1 - depth)
                word_ink = curve(t, WORD_IN) * (1 - curve(t, WORD_OUT))
                place(canvas, word, word_left, word_ink, gate)
            place(canvas, mark, left, opacity)
        return canvas.convert("RGB").tobytes()

    def frame_at(t):
        if t <= MARK_IN[0][0]:
            t = 0
        elif MARK_IN[-1][0] <= t <= OPEN_MARK[0][0] or t >= SETTLED:
            t = MARK_IN[-1][0]
        elif OPEN_MARK[-1][0] <= t <= CLOSE_MARK[0][0]:
            t = OPEN_MARK[-1][0]
        return draw(t)

    return frame_at


def render(args):
    frame_at = make_frames(args.size, args.logo, args.wordmark)
    frame_count = round((SETTLED + args.hold) * args.fps)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as directory:
        staged = Path(directory) / "outro.mp4"
        dimensions = "x".join(map(str, args.size))
        command = [
            "ffmpeg", "-v", "error", "-xerror", "-nostdin",
            "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", dimensions,
            "-framerate", str(args.fps), "-i", "pipe:0", "-an",
            "-vf", "scale=out_color_matrix=bt709:out_range=limited,format=yuv420p",
            "-c:v", "libx264", "-preset", "fast", "-crf", "16",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            "-movflags", "+faststart", str(staged),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            try:
                with encoder.stdin as frames:
                    for index in range(frame_count):
                        frames.write(frame_at(index * args.fps.denominator / args.fps.numerator))
            except BrokenPipeError as exc:
                raise RuntimeError("FFmpeg stopped while receiving frames.") from exc
            if encoder.wait():
                raise RuntimeError("FFmpeg could not write the outro.")
        if args.output.exists():
            raise FileExistsError(f"Output already exists: {args.output}")
        staged.rename(args.output)
    return frame_count


def dimensions(text):
    try:
        width, height = (int(value) for value in text.lower().split("x"))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Use WIDTHxHEIGHT, for example 1920x1080.") from exc
    if min(width, height) <= 0 or width % 2 or height % 2:
        raise argparse.ArgumentTypeError("Width and height must both be positive even numbers.")
    return width, height


def frame_rate(text):
    try:
        rate = Fraction(text)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError("Use a frame rate such as 24 or 30000/1001.") from exc
    if rate <= 0:
        raise argparse.ArgumentTypeError("Frame rate must be positive.")
    return rate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--logo", type=Path, required=True, help="transparent PNG mark")
    parser.add_argument("--wordmark", type=Path, required=True, help="transparent PNG wordmark")
    parser.add_argument("--output", type=Path, required=True, help="destination MP4")
    parser.add_argument("--size", type=dimensions, default=(1920, 1080), help="default 1920x1080")
    parser.add_argument("--fps", type=frame_rate, default=Fraction(24), help="default 24")
    parser.add_argument("--hold", type=float, default=5.375, help="final centered hold, default 5.375 seconds")
    args = parser.parse_args()
    if not isfinite(args.hold) or args.hold < 1 / args.fps:
        parser.error("--hold must span at least one frame.")
    if args.output.suffix.lower() != ".mp4":
        parser.error("--output must end in .mp4.")
    if args.output.exists():
        parser.error(f"Output already exists: {args.output}")
    try:
        total = render(args)
    except (OSError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"Could not render outro: {exc}\n")
    print(f"{args.output} — {total} frames, {float(total / args.fps):.3f} s")


if __name__ == "__main__":
    main()
