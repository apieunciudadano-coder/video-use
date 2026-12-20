"""Cover 1080x1920 from a graded frame: bottom gradient, gold tag pill, 2-3 centred lines, brand.
usage: make_cover.py FRAME.png OUT_DIR "TAG" "line|COLOR" "line|COLOR" [...]   (COLOR = W or G)"""
import sys
from PIL import Image, ImageDraw, ImageFont
frame, out = sys.argv[1], sys.argv[2].rstrip("/") + "/"; tag = sys.argv[3]
lines = [(a.rsplit("|", 1)[0], a.rsplit("|", 1)[1]) for a in sys.argv[4:]]
img = Image.open(frame).convert("RGBA"); W, H = img.size
grad = Image.new("L", (1, H))
for y in range(H):
    t = max(0.0, (y - 950) / (H - 950)); grad.putpixel((0, y), int(225 * min(1, t * 1.6) ** 1.3))
shade = Image.new("RGBA", (W, H), (8, 8, 10, 255)); shade.putalpha(grad.resize((W, H)))
img = Image.alpha_composite(img, shade); d = ImageDraw.Draw(img)
FD = "/usr/share/fonts/opentype/inter/"; BLACK, SEMI = FD + "Inter-Black.otf", FD + "Inter-SemiBold.otf"
GOLD, WHITE = (232, 194, 106, 255), (255, 255, 255, 255)
three = len(lines) >= 3; size = 106 if three else 112; step = 120 if three else 126; y0 = 1232 if three else 1240
f = ImageFont.truetype(BLACK, size)
while max(f.getlength(t) for t, _ in lines) > 960 and size > 70:
    size -= 2; f = ImageFont.truetype(BLACK, size)
ft = ImageFont.truetype(SEMI, 38); tw = ft.getlength(tag)
d.rounded_rectangle([(W - tw) / 2 - 26, 1138, (W + tw) / 2 + 26, 1200], 30, fill=(232, 194, 106, 235))
d.text(((W - tw) / 2, 1146), tag, font=ft, fill=(15, 15, 15, 255))
y = y0
for t, c in lines:
    x = (W - f.getlength(t)) / 2
    d.text((x + 3, y + 4), t, font=f, fill=(0, 0, 0, 160)); d.text((x, y), t, font=f, fill=GOLD if c == "G" else WHITE); y += step
fb = ImageFont.truetype(SEMI, 36); import os; b = os.environ.get("BRAND", "Economía de Bolsillo")
d.text(((W - fb.getlength(b)) / 2, 1610 if three else 1530), b, font=fb, fill=(220, 220, 220, 255))
img.convert("RGB").save(out + "portada.jpg", quality=93)
img.convert("RGB").crop((0, 240, 1080, 1680)).resize((540, 720)).save(out + "portada_grid_preview.jpg", quality=90)
a = img.convert("RGB").resize((540, 960)); g = Image.open(out + "portada_grid_preview.jpg")
c = Image.new("RGB", (1100, 960), (30, 30, 30)); c.paste(a, (0, 0)); c.paste(g, (560, 120)); c.save(out + "review.jpg")
