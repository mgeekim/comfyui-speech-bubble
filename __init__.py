import json
import math
import os
import random
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

DEFAULT_FONT = "Malgun Gothic Bold"
SS = 2  # supersampling, for smooth edges
ROTATED = set("…‥-–—―~〜～ー()[]{}<>（）「」『』《》〈〉【】")  # turned sideways in vertical text
CORNER = set(".,、。")  # moved to the upper right in vertical text


def find_fonts():
    """Map the name of each installed Windows font to its (file, index), fonts with Hangul first."""
    found = {}
    for root in (os.environ.get("WINDIR", r"C:\Windows"), os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows")):
        for path in sorted(Path(root, "Fonts").glob("*")):
            if path.suffix.lower() not in (".ttf", ".otf", ".ttc"):
                continue
            for index in range(32 if path.suffix.lower() == ".ttc" else 1):
                try:
                    font = ImageFont.truetype(str(path), 16, index)
                    # A font without Hangul draws the same "missing" box for both characters.
                    hangul = bytes(font.getmask("가")) != bytes(font.getmask("힣"))
                except OSError:  # past the last face of a collection, or not a scalable font
                    break
                found.setdefault(" ".join(filter(None, font.getname())), (not hangul, str(path), index))
    return {name: found[name][1:] for name in sorted(found, key=lambda name: (found[name][0], name))}


FONTS = find_fonts()


def wrap(text, length, max_width):
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}" if line else word
            if length(candidate) <= max_width:
                line = candidate
                continue
            if line:
                lines.append(line)
            line = ""
            for ch in word:  # a word wider than the bubble breaks between characters
                if line and length(line + ch) > max_width:
                    lines.append(line)
                    line = ""
                line += ch
        lines.append(line)
    return "\n".join(lines)


def vertical_length(text):
    """Length of a vertical line, in font sizes."""
    return sum(0.5 if ch == " " or ch in CORNER else 1 for ch in text)


def draw_vertical(overlay, right, top, wrapped, font, size):
    """Draw each line as a column, the first one at the right."""
    draw = ImageDraw.Draw(overlay)
    for column, line in enumerate(wrapped.split("\n")):
        x, y = right - size * (0.5 + 1.25 * column), top
        for ch in line:
            advance = vertical_length(ch) * size
            middle = y + advance / 2
            if ch in ROTATED:
                glyph = Image.new("L", (2 * size, 2 * size))
                ImageDraw.Draw(glyph).text((size, size), ch, fill=255, font=font, anchor="mm")
                overlay.paste("black", (round(x - size), round(middle - size)), glyph.rotate(-90))
            elif ch in CORNER:
                ink = draw.textbbox((0, 0), ch, font=font)
                draw.text((x + size * 0.35 - (ink[0] + ink[2]) / 2, y + size * 0.2 - (ink[1] + ink[3]) / 2), ch, fill="black", font=font)
            else:
                draw.text((x, middle), ch, fill="black", font=font, anchor="mm")
            y += advance


def shout_outline(cx, cy, rx, ry, spike, seed):
    """Manga shout shape: a few uneven tips around the rx, ry rectangle, joined by shallow inward curves."""
    rng = random.Random(seed)
    corners = [
        (sx * (rx + spike * rng.uniform(0.1, 0.6)), sy * (ry + spike * rng.uniform(0.1, 0.6)))
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    points = []
    for side in range(4):  # top, right, bottom, left
        start, end = corners[side], corners[(side + 1) % 4]
        along = side % 2  # the axis this side runs along; the other axis points outward
        edge = (-ry, rx, ry, -rx)[side]
        count = rng.randint(1, 2) if (rx, ry)[along] >= min(rx, ry) * 1.3 else rng.randint(0, 1)
        tips = [start]
        for i in range(1, count + 1):
            tip = [0, 0]
            tip[along] = start[along] + (end[along] - start[along]) * (i + rng.uniform(-0.25, 0.25)) / (count + 1)
            tip[1 - along] = edge + math.copysign(spike * rng.uniform(0.5, 1), edge)
            tips.append(tip)
        tips.append(end)
        for p, q in zip(tips, tips[1:]):
            # The control point lies on the rectangle, so the curve never cuts into the text.
            control = [0, 0]
            control[along] = p[along] + (q[along] - p[along]) * rng.uniform(0.35, 0.65)
            control[1 - along] = edge
            for step in range(24):
                t = step / 24
                px, py = ((1 - t) ** 2 * p[k] + 2 * t * (1 - t) * control[k] + t * t * q[k] for k in (0, 1))
                points.append((cx + px, cy + py))
    return points


def measure(w, h, text, font_size, max_text_width, shape, font, padding, direction):
    """Lay the text out and size the bubble around it, for a canvas of w by h supersampled pixels."""
    if font not in FONTS:
        raise ValueError(f"Font is not installed: {font}")
    draw = ImageDraw.Draw(Image.new("L", (1, 1)))
    path, index = FONTS[font]
    # Shrink the font until the whole bubble fits in the image.
    while True:
        size = font_size * SS
        font = ImageFont.truetype(path, size, index)
        border = max(SS, round(size * 0.08))
        layout = dict(font=font, spacing=size * 0.25, align="center")
        if direction == "vertical":
            wrapped = wrap(text, vertical_length, h * max_text_width / size)
            columns = wrapped.split("\n")
            box = (0, 0, size * (1.25 * len(columns) - 0.25), size * max(map(vertical_length, columns)))
        else:
            wrapped = wrap(text, font.getlength, w * max_text_width)
            box = draw.multiline_textbbox((0, 0), wrapped, **layout)
        # An ellipse around a rectangle has semi-axes of half the side times sqrt(2).
        fit = 2 if shape == "shout" else math.sqrt(2)
        rx = (box[2] - box[0]) / fit + size * padding
        ry = (box[3] - box[1]) / fit + size * padding
        spike = size * 0.5 + min(rx, ry) * 0.2 if shape == "shout" else 0
        if font_size <= 8 or (2 * (rx + spike + border) <= w and 2 * (ry + spike + border) <= h):
            return font_size, size, border, layout, wrapped, box, rx, ry, spike
        font_size -= 1


def render_bubble(width, height, text, x, y, tail_x, tail_y, font_size, max_text_width, shape, seed, font, padding, direction):
    """Return an RGBA overlay of the given size and the box of the bubble without its tail."""
    w, h = width * SS, height * SS
    overlay = Image.new("RGBA", (w, h))
    draw = ImageDraw.Draw(overlay)
    _, size, border, layout, wrapped, box, rx, ry, spike = measure(
        w, h, text, font_size, max_text_width, shape, font, padding, direction
    )

    def clamp(center, radius, limit):
        margin = min(radius + border, limit / 2)
        return min(max(center * limit, margin), limit - margin)

    cx, cy = clamp(x, rx + spike, w), clamp(y, ry + spike, h)
    if shape == "shout":
        outline = shout_outline(cx, cy, rx, ry, spike, seed)
        draw.polygon(outline, fill="white")
        draw.line(outline + outline[:2], fill="black", width=border, joint="curve")
    else:
        tx, ty = tail_x * w, tail_y * h
        dist = math.hypot(tx - cx, ty - cy) or 1
        half = min(rx, ry) * 0.35
        nx, ny = -(ty - cy) / dist * half, (tx - cx) / dist * half
        tail = [(cx + nx, cy + ny), (tx, ty), (cx - nx, cy - ny)]

        # Black shape grown by the border, then the white shape, so body and tail share one outline.
        draw.ellipse((cx - rx - border, cy - ry - border, cx + rx + border, cy + ry + border), fill="black")
        draw.line(tail, fill="black", width=2 * border, joint="curve")
        draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill="white")
        draw.polygon(tail, fill="white")
    if direction == "vertical":
        draw_vertical(overlay, cx + box[2] / 2, cy - box[3] / 2, wrapped, layout["font"], size)
    else:
        draw.multiline_text(
            (cx - (box[0] + box[2]) / 2, cy - (box[1] + box[3]) / 2), wrapped, fill="black", **layout
        )
    body = tuple(v / SS for v in (cx - rx - spike, cy - ry - spike, cx + rx + spike, cy + ry + spike))
    return overlay.resize((width, height), Image.Resampling.LANCZOS), body


def render_bubbles(width, height, bubbles, seed):
    """Draw the bubbles over each other, the last on top. The box of a bubble without text is None."""
    overlay, boxes = Image.new("RGBA", (width, height)), []
    for i, bubble in enumerate(bubbles):
        text, box = bubble["text"].strip(), None
        if text:
            image, box = render_bubble(width, height, seed=seed + i, **{**bubble, "text": text})
            overlay.alpha_composite(image)
        boxes.append(box)
    return overlay, boxes


def window_sums(grid, h, w):
    """Sum of every h by w window of the grid, by its top left cell."""
    total = np.pad(grid, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    return total[h:, w:] - total[:-h, w:] - total[h:, :-w] + total[:-h, :-w]


def auto_place(width, height, bubbles, person, face):
    """Move each bubble to the spot nearest to its x, y that covers no person and no other bubble.

    person and face are 0/1 grids over the image. Without a free spot the font shrinks a little, and then
    the spot that covers the least is taken. Faces and other bubbles weigh far more than bodies.
    """
    rows, cols = person.shape
    cost = person + 20.0 * face
    placed = []
    for bubble in bubbles:
        bubble = {**bubble, "text": bubble["text"].strip()}
        placed.append(bubble)
        if not bubble["text"]:
            continue
        keys = ("text", "font_size", "max_text_width", "shape", "font", "padding", "direction")
        first = None
        for shrink in (1, 0.85, 0.7):
            if first:
                bubble["font_size"] = max(8, round(first * shrink))
            size, _, border, *_, rx, ry, spike = measure(width * SS, height * SS, **{k: bubble[k] for k in keys})
            first = first or size
            w = min(cols, math.ceil(2 * (rx + spike + border) / (width * SS) * cols))
            h = min(rows, math.ceil(2 * (ry + spike + border) / (height * SS) * rows))
            sums = window_sums(cost, h, w)
            if sums.min() < 0.5:
                break
        spots = np.argwhere(sums < sums.min() + 0.5)
        offsets = ((spots + (h / 2, w / 2)) / (rows, cols) - (bubble["y"], bubble["x"])) * (height, width)
        top, left = map(int, spots[np.hypot(*offsets.T).argmin()])
        cost[top:top + h, left:left + w] += 20
        x, y = (left + w / 2) / cols, (top + h / 2) / rows

        # The tail points to the nearest face, or body, and stays short. Without either it is hidden.
        tail_x, tail_y = x, y
        target = np.argwhere(face if face.any() else person)
        if len(target):
            dy, dx = ((target + 0.5) / (rows, cols) - (y, x)).T * ((height,), (width,))
            distance = np.hypot(dx, dy)
            near = distance.argmin()
            reach = min(1, 0.8 * math.hypot(w / cols * width, h / rows * height) / max(distance[near], 1))
            tail_x, tail_y = x + float(dx[near]) * reach / width, y + float(dy[near]) * reach / height
        bubble.update(x=x, y=y, tail_x=tail_x, tail_y=tail_y)
    return placed


class SpeechBubble:
    DESCRIPTION = (
        "Draws a speech bubble on the image. Drag bubbles on the preview to place them. The inputs edit the selected bubble. Positions are fractions of the image size (0,0 = top left). "
        "Put the tail tip inside the bubble to hide the tail."
    )

    @classmethod
    def INPUT_TYPES(cls):
        def fraction(default, tooltip, low=0.0):
            return ("FLOAT", {"default": default, "min": low, "max": 1.0, "step": 0.01, "tooltip": tooltip})

        return {
            "required": {
                "images": ("IMAGE",),
                "text": ("STRING", {"multiline": True, "default": "안녕하세요!"}),
                "x": fraction(0.5, "Bubble center, left to right"),
                "y": fraction(0.2, "Bubble center, top to bottom"),
                "tail_x": fraction(0.5, "Tail tip (the speaker's mouth), left to right"),
                "tail_y": fraction(0.45, "Tail tip (the speaker's mouth), top to bottom"),
                "font_size": ("INT", {"default": 40, "min": 8, "max": 512, "tooltip": "Pixels. Shrinks if the bubble does not fit"}),
                "max_text_width": fraction(0.4, "Text wraps beyond this fraction of the image width (of its height when vertical)", 0.05),
                "shape": (["shout", "round"], {"tooltip": "shout: random manga shout bubble without a tail, round: ellipse with a tail"}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xFFFFFFFF, "control_after_generate": True, "tooltip": "Picks the random outline of the shout shape"}),
                "font": (list(FONTS), {"default": DEFAULT_FONT, "tooltip": "Installed Windows fonts, those with Hangul first"}),
                "padding": ("FLOAT", {"default": 0.5, "min": 0.0, "max": 5.0, "step": 0.1, "tooltip": "Space around the text, as a multiple of the font size"}),
                "direction": (["horizontal", "vertical"], {"tooltip": "vertical: top to bottom, columns from right to left"}),
            },
            # Written by js/speech_bubble.js: {"selected": index, "others": [bubbles]}. The inputs above are the selected one.
            "optional": {
                "bubbles": ("STRING", {"default": ""}),
                "placement": (["manual", "auto"], {"tooltip": "auto: moves each bubble from its x, y to the nearest spot that does not cover the person_mask"}),
                "person_mask": ("MASK", {"tooltip": "Needed for auto placement"}),
                "face_mask": ("MASK", {"tooltip": "Faces stay clear even when a body must be covered. Tails point to them"}),
            },
        }

    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "add_bubble"
    CATEGORY = "image"

    def add_bubble(self, images, text, seed, bubbles="", placement="manual", person_mask=None, face_mask=None, **options):
        ui = {}
        if __name__ != "__main__":
            from nodes import PreviewImage

            # The clean input image, shown behind the bubble in js/speech_bubble.js.
            ui = {"bubble_source": PreviewImage().save_images(images[:1])["ui"]["images"]}
        drawn = [{"text": text, **options}]
        if bubbles:
            state = json.loads(bubbles)
            drawn = state["others"]
            drawn.insert(state["selected"], {"text": text, **options})
        _, height, width, _ = images.shape
        if placement == "auto":
            if person_mask is None:
                raise ValueError("Auto placement needs a person_mask")

            def grid(mask):  # 1 where any mask of the batch touches the cell, at most 128 cells a side
                cells = tuple(max(1, round(side * 128 / max(width, height))) for side in (height, width))
                mask = mask.reshape(-1, *mask.shape[-2:]).amax(0, keepdim=True).float().cpu()
                return (torch.nn.functional.adaptive_max_pool2d(mask, cells)[0] > 0.5).numpy().astype(float)

            person = grid(person_mask)
            face = np.zeros_like(person) if face_mask is None else grid(face_mask)
            drawn = auto_place(width, height, drawn, person, face)
            ui["bubble_placed"] = [
                {k: bubble[k] for k in ("x", "y", "tail_x", "tail_y", "font_size")} for bubble in drawn
            ]
        overlay, boxes = render_bubbles(width, height, drawn, seed)
        if not any(boxes):
            return {"ui": ui, "result": (images,)}
        overlay = np.asarray(overlay, dtype=np.float32) / 255
        overlay = torch.from_numpy(overlay).to(images)
        alpha = overlay[..., 3:]
        color = torch.ones_like(images[0])  # an alpha channel, if any, becomes opaque under the bubble
        color[..., :3] = overlay[..., :3]
        return {"ui": ui, "result": (images * (1 - alpha) + color * alpha,)}


WEB_DIRECTORY = "./js"
NODE_CLASS_MAPPINGS = {"SpeechBubble": SpeechBubble}
NODE_DISPLAY_NAME_MAPPINGS = {"SpeechBubble": "말풍선 추가 (Speech Bubble)"}


if __name__ != "__main__":
    import asyncio
    import io

    from aiohttp import web
    from server import PromptServer

    @PromptServer.instance.routes.post("/speech_bubble/preview")
    async def preview(request):
        """The bubbles alone as a PNG, drawn by the same code as the final image, with their boxes in a header."""

        def draw(data):
            width, height = int(data["width"]), int(data["height"])
            sizes = [bubble["font_size"] for bubble in data["bubbles"]]
            if not (0 < width <= 1024 and 0 < height <= 1024 and all(1 <= size <= 1024 for size in sizes)):
                raise ValueError("size out of range")
            image, boxes = render_bubbles(width, height, data["bubbles"], data["seed"])
            buffer = io.BytesIO()
            image.save(buffer, "PNG", compress_level=1)
            return buffer.getvalue(), json.dumps(boxes)

        try:
            body, boxes = await asyncio.to_thread(draw, await request.json())
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            return web.Response(status=400, text=str(e))
        return web.Response(body=body, content_type="image/png", headers={"X-Bubble-Boxes": boxes})


if __name__ == "__main__":  # self-check: python_embeded\python.exe __init__.py
    opts = dict(x=0.5, y=0.2, tail_x=0.5, tail_y=0.9, font_size=40, max_text_width=0.4, font=DEFAULT_FONT, padding=0.5, direction="horizontal")
    for ch, shape in ((3, "round"), (4, "round"), (3, "shout"), (4, "shout")):
        opts.update(shape=shape, seed=1)
        src = torch.full((2, 512, 384, ch), 0.5)
        out = SpeechBubble().add_bubble(src, "안녕하세요! 반갑습니다", **opts)["result"][0]
        assert out.shape == src.shape and out.min() >= 0 and out.max() <= 1
        assert torch.equal(out[0], out[1]) and (out[0, ..., :3] > 0.99).any()
        assert torch.equal(out[:, -5:], src[:, -5:])  # untouched outside the bubble
    assert SpeechBubble().add_bubble(src, "  ", **opts)["result"][0] is src
    for seed in range(200):  # the outline stays between the text rectangle and the reserved space
        for px, py in shout_outline(0, 0, 100, 60, 30, seed):
            assert (abs(px) >= 99.9 or abs(py) >= 59.9) and abs(px) <= 130.1 and abs(py) <= 90.1
    assert shout_outline(0, 0, 100, 60, 30, 1) != shout_outline(0, 0, 100, 60, 30, 2)
    # three bubbles, the selected one (from the inputs) in the middle, one of them empty
    style = {k: v for k, v in opts.items() if k != "seed"}
    first, last = {**style, "text": "하나", "x": 0.2, "y": 0.2}, {**style, "text": " "}
    state = json.dumps({"selected": 1, "others": [first, last]})
    src = torch.full((1, 512, 512, 3), 0.5)
    out = SpeechBubble().add_bubble(src, "둘", bubbles=state, **{**opts, "x": 0.8, "y": 0.8})["result"][0]
    assert (out[0, :200, :200] > 0.99).any() and (out[0, 312:, 312:] > 0.99).any()
    boxes = render_bubbles(512, 512, [first, {**style, "text": "둘", "x": 0.8, "y": 0.8}, last], 1)[1]
    assert boxes[0][2] < 256 < boxes[1][0] and boxes[2] is None

    # auto placement: a person fills the middle, so bubbles go to the sides and off each other
    person = torch.zeros((1, 512, 512))
    person[:, 100:, 150:350] = 1
    auto = dict(placement="auto", person_mask=person, face_mask=None)
    state = json.dumps({"selected": 0, "others": [{**style, "text": "둘", "font_size": 30}]})
    for seed in range(5):
        run = {**opts, **auto, "seed": seed, "font_size": 30, "bubbles": state}
        out = SpeechBubble().add_bubble(src, "하나", **run)["result"][0]
        assert torch.equal(out * person[..., None], src * person[..., None]) and not torch.equal(out, src)
    full = np.ones((128, 128))
    face = np.zeros((128, 128))
    face[:64] = 1
    spot = auto_place(512, 512, [{**style, "text": "하나"}], full, face)[0]
    assert spot["y"] > 0.5 and spot["font_size"] == 28  # nowhere free: smaller, and off the face
    middle = np.zeros((128, 128))
    middle[:, 50:78] = 1
    small = {**style, "text": "하나", "font_size": 30}
    for x, y in ((0.2, 0.3), (0.8, 0.7)):  # a free spot is kept, give or take a cell
        spot = auto_place(512, 512, [{**small, "x": x, "y": y}], middle, face * 0)[0]
        assert math.hypot(spot["x"] - x, spot["y"] - y) < 0.02
    for x in (0.45, 0.55):  # on the person: off to the nearer side, at the same height
        spot = auto_place(512, 512, [{**small, "x": x, "y": 0.5}], middle, face * 0)[0]
        assert (spot["x"] < 50 / 128) == (x < 0.5) and abs(spot["y"] - 0.5) < 0.02
    pair = auto_place(512, 512, [{**small, "x": 0.2, "y": 0.5}] * 2, middle, face * 0)
    assert abs(pair[0]["y"] - pair[1]["y"]) > 0.1 and pair[1]["x"] < 0.5  # same spot: side by side

    def bubble_area(**changes):
        return np.count_nonzero(np.asarray(render_bubble(800, 800, "안녕하세요!", **{**opts, **changes})[0])[..., 3])

    assert bubble_area(padding=2) > bubble_area() > bubble_area(padding=0)
    print(len(FONTS), "fonts:", *list(FONTS)[:40], sep=" | ")
    assert bubble_area(font=next(f for f in FONTS if f != DEFAULT_FONT)) > 0
    tall = render_bubble(800, 800, "안녕하세요!", **{**opts, "direction": "vertical", "max_text_width": 1})[0].getbbox()
    assert tall[3] - tall[1] > tall[2] - tall[0]
    assert wrap("가나 다라마.", vertical_length, 3.5) == "가나\n다라마."
    path, index = FONTS[DEFAULT_FONT]
    font = ImageFont.truetype(path, 40, index)
    assert all(font.getlength(s) <= 100 for s in wrap("가나다라마바사아자차", font.getlength, 100).split("\n"))
    # tail tip at the bubble center, corner position, and text far too long for the image
    SpeechBubble().add_bubble(src, "긴 문장 " * 60, **{**opts, "x": 0, "y": 0, "tail_x": 0.5, "tail_y": 0.5})
    print("ok")
