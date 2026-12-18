"""Generates the game's illustrated art assets as PNG files.

Everything is drawn with Pillow: gradient skies, soft clouds, layered hills,
a skyline, a bamboo pipe, and a plump bird. Run with:

    python tools/make_art.py

Re-running overwrites the PNGs in assets/.
"""

import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

SS = 3  # supersampling factor for hard-edged sprites


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return tuple(int(round(lerp(c1[i], c2[i], t))) for i in range(3))


def vertical_gradient(size, top, bottom):
    """Fast vertical gradient (built from a 1px column then stretched)."""
    width, height = size
    strip = Image.new("RGB", (1, height))
    pixels = strip.load()
    for y in range(height):
        pixels[0, y] = mix(top, bottom, y / max(1, height - 1))
    return strip.resize((width, height), Image.BILINEAR).convert("RGBA")


def horizontal_gradient(size, left, right):
    width, height = size
    strip = Image.new("RGB", (width, 1))
    pixels = strip.load()
    for x in range(width):
        pixels[x, 0] = mix(left, right, x / max(1, width - 1))
    return strip.resize((width, height), Image.BILINEAR).convert("RGBA")


def radial_gradient(size, light_xy, inner, outer, radius=1.4):
    """Small radial gradient, scaled up. Cheap and smooth."""
    width, height = size
    grad = Image.new("RGBA", (width, height))
    pixels = grad.load()
    lx, ly = light_xy
    for y in range(height):
        for x in range(width):
            dx = (x - lx) / max(1.0, width * radius)
            dy = (y - ly) / max(1.0, height * radius)
            dist = min(1.0, math.sqrt(dx * dx + dy * dy))
            pixels[x, y] = mix(inner, outer, dist) + (255,)
    return grad


def radial_glow(size, center, radius, color, peak=150):
    """Soft additive light blob."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    steps = 36
    for i in range(steps, 0, -1):
        r = radius * i / steps
        alpha = int(peak * (1.0 - i / steps) ** 1.8)
        draw.ellipse(
            [center[0] - r, center[1] - r, center[0] + r, center[1] + r],
            fill=color + (alpha,),
        )
    return layer.filter(ImageFilter.GaussianBlur(radius * 0.06))


def cloud(layer, x, y, scale=1.0, alpha=225, color=(255, 255, 255)):
    """Draw one puffy cartoon cloud onto an RGBA layer."""
    puffs = [
        (-62, 12, 34),
        (-28, -10, 46),
        (10, -20, 52),
        (48, -4, 40),
        (80, 14, 28),
        (4, 20, 44),
    ]
    draw = ImageDraw.Draw(layer)
    for dx, dy, r in puffs:
        draw.ellipse(
            [
                x + dx * scale - r * scale,
                y + dy * scale - r * scale,
                x + dx * scale + r * scale,
                y + dy * scale + r * scale,
            ],
            fill=color + (alpha,),
        )
    return layer


def hill_layer(size, base_y, amp, freq, phase, color):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    width, height = size
    points = [(0, height)]
    for x in range(0, width + 1, 3):
        t = x / width
        y = (
            base_y
            + amp * math.sin(t * freq * 2 * math.pi + phase)
            + amp * 0.38 * math.sin(t * freq * 3.3 * 2 * math.pi + phase * 1.7)
        )
        points.append((x, y))
    points.append((width, height))
    draw.polygon(points, fill=color)
    return layer


# --------------------------------------------------------------------------
# background
# --------------------------------------------------------------------------
def make_background(path, width=960, height=600):
    image = vertical_gradient((width, height), (62, 145, 224), (198, 233, 252))

    # warm sunlight in the upper right
    image = Image.alpha_composite(image, radial_glow((width, height), (width * 0.78, height * 0.14), width * 0.55, (255, 238, 190), peak=120))
    image = Image.alpha_composite(image, radial_glow((width, height), (width * 0.78, height * 0.14), width * 0.13, (255, 250, 220), peak=200))

    # soft high clouds
    clouds = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    cloud(clouds, width * 0.16, height * 0.17, 1.05, 150)
    cloud(clouds, width * 0.52, height * 0.10, 0.78, 120)
    cloud(clouds, width * 0.88, height * 0.28, 0.66, 95)
    clouds = clouds.filter(ImageFilter.GaussianBlur(1.2))
    image = Image.alpha_composite(image, clouds)

    # hazy skyline behind the hills
    random.seed(7)
    skyline = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(skyline)
    x = -10
    while x < width + 20:
        bw = random.randint(20, 48)
        bh = random.randint(26, 104)
        top = height * 0.62 - bh
        draw.rectangle([x, top, x + bw, height * 0.66], fill=(150, 176, 200, 205))
        if random.random() < 0.3:
            draw.rectangle([x + bw * 0.45, top - 20, x + bw * 0.55, top], fill=(150, 176, 200, 205))
        x += bw + random.randint(4, 14)
    skyline = skyline.filter(ImageFilter.GaussianBlur(1.1))
    image = Image.alpha_composite(image, skyline)

    # rolling hills, far to near
    image = Image.alpha_composite(image, hill_layer((width, height), height * 0.655, 16, 1.6, 0.4, (120, 158, 176, 220)))
    image = Image.alpha_composite(image, hill_layer((width, height), height * 0.705, 22, 2.3, 2.1, (104, 156, 128, 235)))
    image = Image.alpha_composite(image, hill_layer((width, height), height * 0.755, 18, 1.4, 4.0, (84, 148, 104, 245)))

    # atmospheric haze along the horizon
    haze = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ImageDraw.Draw(haze).rectangle([0, height * 0.70, width, height * 0.78], fill=(222, 240, 248, 70))
    image = Image.alpha_composite(image, haze.filter(ImageFilter.GaussianBlur(14)))

    image.convert("RGB").save(path, "PNG")
    print("wrote", path)


def make_clouds(path, width=1200, height=280):
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    random.seed(21)
    for _ in range(7):
        x = random.uniform(40, width - 40)
        y = random.uniform(50, height - 50)
        scale = random.uniform(0.45, 0.95)
        alpha = random.randint(120, 210)
        cloud(layer, x, y, scale, alpha)
        # draw wrapped copies so the strip tiles without a seam
        span = 115 * scale
        if x - span < 0:
            cloud(layer, x + width, y, scale, alpha)
        if x + span > width:
            cloud(layer, x - width, y, scale, alpha)
    layer = layer.filter(ImageFilter.GaussianBlur(1.6))
    layer.save(path, "PNG")
    print("wrote", path)


# --------------------------------------------------------------------------
# ground
# --------------------------------------------------------------------------
def make_ground(path, width=960, height=96):
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    soil_top = int(height * 0.30)
    draw.rectangle([0, soil_top, width, height], fill=(94, 62, 38, 255))

    # soil shading
    soil = vertical_gradient((width, height - soil_top), (122, 82, 50), (70, 45, 28)).convert("RGBA")
    image.paste(soil, (0, soil_top))

    # grass band
    grass = vertical_gradient((width, height), (126, 200, 82), (74, 148, 58)).convert("RGBA")
    grass_mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(grass_mask).rectangle([0, 0, width, soil_top + 2], fill=255)
    image.paste(grass, (0, 0), grass_mask)

    # grass blades along the top edge
    random.seed(3)
    for _ in range(340):
        x = random.uniform(-6, width + 6)
        h = random.uniform(7, 19)
        lean = random.uniform(-5, 5)
        w = random.uniform(1.6, 3.4)
        shade = random.choice([(150, 216, 96, 255), (108, 178, 66, 255), (86, 158, 58, 255)])
        for dx in (0, -width, width):
            if -10 < x + dx < width + 10:
                draw.polygon(
                    [(x + dx - w, soil_top + 4), (x + dx + w, soil_top + 4), (x + dx + lean, soil_top + 4 - h)],
                    fill=shade,
                )

    # soil line shadow
    draw.rectangle([0, soil_top - 3, width, soil_top + 2], fill=(56, 92, 44, 255))
    draw.rectangle([0, soil_top + 3, width, soil_top + 5], fill=(62, 40, 24, 90))

    # pebbles and roots
    for _ in range(150):
        x = random.uniform(0, width)
        y = random.uniform(soil_top + 10, height - 6)
        r = random.uniform(1.6, 4.2)
        shade = random.choice([(140, 112, 86, 180), (78, 54, 36, 190), (160, 132, 104, 150)])
        for dx in (0, -width, width):
            if -8 < x + dx < width + 8:
                draw.ellipse([x + dx - r, y - r * 0.72, x + dx + r, y + r * 0.72], fill=shade)

    for _ in range(18):
        x = random.uniform(0, width)
        y = random.uniform(soil_top + 14, height - 18)
        length = random.uniform(12, 30)
        for dx in (0, -width, width):
            if -32 < x + dx < width + 32:
                draw.arc([x + dx, y, x + dx + length, y + random.uniform(10, 26)], 200, 340, fill=(58, 38, 22, 150), width=2)

    image.save(path, "PNG")
    print("wrote", path)


# --------------------------------------------------------------------------
# pipe
# --------------------------------------------------------------------------
def make_pipe_body(path, width=110, height=360):
    """A bamboo stalk segment. Vertically uniform, so it tiles seamlessly."""
    image = horizontal_gradient((width, height), (38, 84, 44), (150, 200, 104)).convert("RGBA")
    draw = ImageDraw.Draw(image)

    # cylindrical highlight
    highlight = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    hdraw = ImageDraw.Draw(highlight)
    hdraw.ellipse([-width * 0.30, -height * 0.35, width * 0.62, height * 1.35], fill=(214, 240, 160, 110))
    highlight = highlight.filter(ImageFilter.GaussianBlur(width * 0.13))
    image = Image.alpha_composite(image, highlight)

    # vertical bamboo grain
    random.seed(11)
    for _ in range(26):
        x = random.uniform(4, width - 4)
        draw.line([(x, 0), (x + random.uniform(-2, 2), height)], fill=(30, 70, 36, 55), width=random.randint(1, 2))

    # soft dark edges
    edge = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    edraw = ImageDraw.Draw(edge)
    edraw.rectangle([0, 0, 9, height], fill=(20, 52, 26, 120))
    edraw.rectangle([width - 10, 0, width, height], fill=(20, 52, 26, 140))
    edge = edge.filter(ImageFilter.GaussianBlur(4))
    image = Image.alpha_composite(image, edge)

    image.save(path, "PNG")
    print("wrote", path)


def make_pipe_cap(path, width=130, height=34):
    image = horizontal_gradient((width, height), (34, 78, 40), (158, 206, 108)).convert("RGBA")
    draw = ImageDraw.Draw(image)

    draw.rectangle([0, height - 8, width, height], fill=(24, 56, 28, 190))
    draw.rectangle([0, 0, width, 6], fill=(196, 226, 140, 150))

    highlight = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ImageDraw.Draw(highlight).ellipse(
        [-width * 0.12, -height * 0.55, width * 0.55, height * 1.5], fill=(220, 244, 170, 110)
    )
    highlight = highlight.filter(ImageFilter.GaussianBlur(width * 0.05))
    image = Image.alpha_composite(image, highlight)

    # rounded rim
    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, width - 1, height - 1], radius=7, fill=255)
    image.putalpha(mask)

    image.save(path, "PNG")
    print("wrote", path)


# --------------------------------------------------------------------------
# bird
# --------------------------------------------------------------------------
def make_bird(path, width=150, height=140):
    w, h = width * SS, height * SS
    image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    outline = (108, 62, 24, 255)

    def box(x0, y0, x1, y1):
        return [x0 * SS, y0 * SS, x1 * SS, y1 * SS]

    # tail feathers
    draw.polygon([(28 * SS, 58 * SS), (2 * SS, 42 * SS), (10 * SS, 70 * SS)], fill=(240, 152, 48, 255), outline=outline, width=2 * SS)
    draw.polygon([(28 * SS, 70 * SS), (0 * SS, 74 * SS), (14 * SS, 92 * SS)], fill=(226, 128, 40, 255), outline=outline, width=2 * SS)

    # body and head share one silhouette so the outline never cuts across the face
    body_box = box(20, 26, 122, 122)
    head_box = box(64, 14, 124, 74)

    silhouette = Image.new("L", (w, h), 0)
    sdraw = ImageDraw.Draw(silhouette)
    sdraw.ellipse(body_box, fill=255)
    sdraw.ellipse(head_box, fill=255)

    body_grad = radial_gradient((w, h), (w * 0.32, h * 0.24), (255, 240, 150), (248, 172, 64), radius=1.6)
    body = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    body.paste(body_grad, (0, 0), silhouette)
    image = Image.alpha_composite(image, body)

    # brighter head, blended softly into the body
    head_mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(head_mask).ellipse(head_box, fill=255)
    head_mask = ImageChops.multiply(
        head_mask.filter(ImageFilter.GaussianBlur(7 * SS)), silhouette
    )
    head_grad = radial_gradient((w, h), (w * 0.68, h * 0.14), (255, 240, 150), (242, 152, 48), radius=1.05)
    head = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    head.paste(head_grad, (0, 0), head_mask)
    image = Image.alpha_composite(image, head)

    # one clean outline around the whole silhouette
    eroded = silhouette.filter(ImageFilter.MinFilter(7))
    ring = ImageChops.subtract(silhouette, eroded)
    ring_layer = Image.new("RGBA", (w, h), outline)
    ring_layer.putalpha(ring)
    image = Image.alpha_composite(image, ring_layer)

    draw = ImageDraw.Draw(image)

    # teal wing with feather tips
    wing = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    wdraw = ImageDraw.Draw(wing)
    wdraw.polygon([(46 * SS, 102 * SS), (28 * SS, 116 * SS), (54 * SS, 110 * SS)], fill=(36, 140, 140, 255))
    wdraw.polygon([(60 * SS, 106 * SS), (44 * SS, 120 * SS), (66 * SS, 112 * SS)], fill=(36, 140, 140, 255))
    wdraw.ellipse(box(38, 54, 94, 108), fill=(48, 166, 164, 255), outline=outline, width=2 * SS)
    wdraw.ellipse(box(48, 62, 84, 90), fill=(100, 216, 210, 165))
    wing = wing.rotate(-12, resample=Image.BICUBIC, center=(int(66 * SS), int(82 * SS)))
    image = Image.alpha_composite(image, wing)

    draw = ImageDraw.Draw(image)

    # beak
    draw.polygon(
        [(116 * SS, 46 * SS), (148 * SS, 56 * SS), (116 * SS, 68 * SS)],
        fill=(246, 160, 42, 255), outline=outline, width=2 * SS,
    )
    draw.polygon(
        [(116 * SS, 56 * SS), (148 * SS, 56 * SS), (116 * SS, 68 * SS)],
        fill=(226, 120, 34, 255),
    )

    # eye
    draw.ellipse(box(76, 26, 108, 58), fill=(255, 252, 244, 255), outline=outline, width=2 * SS)
    draw.ellipse(box(88, 34, 102, 50), fill=(38, 32, 30, 255))
    draw.ellipse(box(90, 35, 96, 41), fill=(255, 255, 255, 235))

    # top light and belly shade
    shine = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(shine).ellipse(box(38, 32, 86, 64), fill=(255, 255, 255, 90))
    shine = shine.filter(ImageFilter.GaussianBlur(9 * SS))
    image = Image.alpha_composite(image, shine)

    belly = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(belly).ellipse(box(44, 86, 116, 126), fill=(255, 214, 150, 90))
    belly = belly.filter(ImageFilter.GaussianBlur(10 * SS))
    image = Image.alpha_composite(image, belly)

    image = image.resize((width, height), Image.LANCZOS)
    image.save(path, "PNG")
    print("wrote", path)


# --------------------------------------------------------------------------
def main():
    os.makedirs(ASSETS, exist_ok=True)
    make_background(os.path.join(ASSETS, "background.png"))
    make_clouds(os.path.join(ASSETS, "clouds.png"))
    make_ground(os.path.join(ASSETS, "ground.png"))
    make_pipe_body(os.path.join(ASSETS, "pipe_body.png"))
    make_pipe_cap(os.path.join(ASSETS, "pipe_cap.png"))
    make_bird(os.path.join(ASSETS, "bird.png"))
    print("done")


if __name__ == "__main__":
    main()
