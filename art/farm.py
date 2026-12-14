"""Kumpulan aset visual KopiTani Tycoon — gaya pixel art 2D tampak samping.

Semua objek digambar prosedural dengan Pycairo (tanpa PNG/JPG luar): setiap
aset dibangun sebagai grid piksel logis (``pixel.Sprite``) lalu diberi garis
luar gelap otomatis, sorot, dan bayangan bertingkat. Satu piksel = 2 unit
world (grid 480x270). Referensi gaya: folder ``docs/reference-terraria/``; desain objek
dan karakter orisinal untuk kopi.

Koordinat fungsi bangunan memakai titik kiri-atas, kecuali fungsi yang
menerima titik tengah/pangkal. Setiap fungsi menjaga state Cairo.

Tahap pohon: 0=tunas, 1=daun muda, 2=berbunga, 3=berbuah.
Kematangan buah: 0.0=hijau, 0.5=kuning/oranye, 1.0=merah.
"""
import math
import random

import cairo
from functools import lru_cache

from art import colors as C
from art.pixel import P, Sprite, block, layer, snap, text
from art.pixel.core import bricks, hash01, planks, texture
from art.pixel.image import draw_png

GROUND_Y = 466  # garis tanah world pada scene outdoor


def _k(scale):
    """Kelipatan ukuran piksel; pixel art tidak diskalakan pecahan."""
    return max(1, round(float(scale)))


# ----------------------------------------------------------------- latar
@lru_cache(maxsize=8)
def _cloud_sprite(seed=0, size=1):
    """Sprite awan acak (seed) untuk langit kebun."""
    rng = random.Random(seed)
    w = 34 + 12 * size
    s = Sprite(w + 4, 20)
    for i in range(3 + size):
        cx = 7 + i * (w - 12) / (2 + size) + rng.uniform(-1, 1)
        s.disc(cx, 12 - (i % 2) * 2.5, 5 + rng.uniform(0, 2.5), C.PX_CLOUD)
    s.rect(4, 12, w - 6, 5, C.PX_CLOUD)
    for (x, y) in list(s.px):
        if (x, y + 1) not in s.px or y >= 16:
            s.set(x, y, C.PX_CLOUD_SHADE)
    return s


@lru_cache(maxsize=4)
def _sun_sprite(radius=9):
    """Sprite matahari bulat dua lapis untuk langit siang."""
    s = Sprite(radius * 2 + 2, radius * 2 + 2)
    s.disc(radius + 1, radius + 1, radius, C.PX_SUN)
    s.disc(radius, radius, radius - 3, C.PX_SUN_CORE)
    return s


def _tree_silhouette(s, x, base, height, color, light, rng, pine):
    """Siluet pohon jauh (pinus/bulat) pada sprite hutan latar."""
    if pine:
        for row in range(height):
            half = int((row % 7) * 0.9 + row * 0.22) + 1
            for xx in range(x - half, x + half + 1):
                s.set(xx, base - height + row,
                      light if xx == x - half else color)
    else:
        trunk = max(4, height // 3)
        s.rect(x, base - trunk, 2, trunk, C.darken(color, 0.25))
        r = height / 3.2
        cy = base - trunk - r + 2
        for dx, dy, rr in ((0, 0, r), (-r * 0.6, r * 0.35, r * 0.7),
                           (r * 0.6, r * 0.3, r * 0.7)):
            s.disc(x + 1 + dx, cy + dy, rr, color)
        s.disc(x - r * 0.25, cy - r * 0.3, r * 0.45, light)


TAU = math.tau


def _sky_sprite(W, H, g):
    """Langit berpita dengan dithering kotak-kotak di batas pita (diam)."""
    s = Sprite(W, H)
    bands = C.PX_SKY
    for y in range(g):
        t = y / g * len(bands)
        i = min(len(bands) - 1, int(t))
        nxt = bands[min(len(bands) - 1, i + 1)]
        for x in range(W):
            dither = t - i > 0.78 and (x + y) % 2 == 0
            s.set(x, y, nxt if dither else bands[i])
    return s


def _mountain_sprite(W, H, g):
    """Gunung jauh; gelombang sinus periodik agar bisa diulang mulus."""
    s = Sprite(W, H)
    for x in range(W):
        top = int(150 - 22 * math.sin(TAU * 2 * x / W)
                  - 14 * math.sin(TAU * 5 * x / W + 1.3)
                  - 8 * math.sin(TAU * 11 * x / W + 0.4))
        for y in range(top, g):
            s.set(x, y, C.PX_MOUNTAIN_LIGHT if y - top < 2 else C.PX_MOUNTAIN)
    return s


def _far_forest_sprite(W, H, g):
    """Hutan jauh (pinus + pohon bulat) dan semak padat; ujung menyambung."""
    s = Sprite(W, H)
    rng = random.Random(11)
    x = 0
    while x < W:
        height = rng.randint(26, 48)
        pine = rng.random() < 0.6
        for shift in (-W, 0, W):  # gambar juga di sisi lain agar seamless
            _tree_silhouette(s, x + shift, g - 6, height, C.PX_FOREST_FAR,
                             C.PX_FOREST_FAR_LIGHT, random.Random(x), pine)
        x += rng.randint(9, 17)
    for x in range(W):
        top = g - 9 - int(2 * math.sin(TAU * 15 * x / W) + hash01(x, 3) * 2)
        for y in range(top, g):
            s.set(x, y, C.PX_FOREST_FAR)
    return s


def _ground_sprite(W, H, g):
    """Hutan dekat + rumput + tanah; diulang tiap 960 unit sepanjang dunia."""
    s = Sprite(W, H)
    rng = random.Random(12)
    for x in (18, 136, 222, 300, 382, 470):
        px = x + rng.randint(-4, 4)
        height = rng.randint(52, 72)
        # Gambar juga di sisi lain periode agar pohon di tepi tidak terpotong.
        for shift in (-W, 0, W):
            _tree_silhouette(s, px + shift, g, height, C.PX_FOREST,
                             C.PX_FOREST_LIGHT, rng, False)
    texture(s, 0, g, W, H - g, C.PX_DIRT, C.PX_DIRT_LIGHT, C.PX_DIRT_DARK,
            seed=5, density=0.18)
    for x in range(W):
        s.set(x, g, C.PX_GRASS_LIGHT)
        s.set(x, g + 1, C.PX_GRASS)
        s.set(x, g + 2, C.PX_GRASS)
        if hash01(x, 9) < 0.55:
            s.set(x, g + 3, C.PX_GRASS_DARK)
        if hash01(x, 10) < 0.25:
            s.set(x, g + 4, C.PX_GRASS_DARK)
        blade = hash01(x, 12)
        if blade < 0.18:
            s.set(x, g - 1, C.PX_GRASS)
            if blade < 0.06:
                s.set(x, g - 2, C.PX_GRASS_LIGHT)
    for i in range(18):
        sx, sy = rng.randrange(W - 3), rng.randrange(g + 8, H - 3)
        s.rect(sx, sy, 3, 2, C.PX_STONE)
        s.set(sx, sy, C.PX_STONE_LIGHT)
    return s


# (nama, faktor parallax, pembuat sprite). 1 = menempel dunia.
BACKGROUND_LAYERS = (("mountains", 0.15, _mountain_sprite),
                     ("far-forest", 0.4, _far_forest_sprite),
                     ("ground", 1.0, _ground_sprite))
CLOUDS = ((60, 112, 1), (250, 150, 0), (640, 108, 2), (860, 160, 1))


def draw_background(ctx, width=960, height=540, camera=0.0):
    """Lapis parallax gunung, hutan, tanah (tanpa langit). ctx dalam
    koordinat layar; ``camera`` = x kiri layar di dunia."""
    W, H, g = width // P, height // P, GROUND_Y // P
    for name, factor, make in BACKGROUND_LAYERS:
        offset = -snap(camera * factor) % width
        for dx in ((offset - width, offset) if offset else (0,)):
            ctx.save()
            ctx.translate(dx, 0)
            layer(ctx, ("bg-" + name, width, height), width, height,
                  lambda c, make=make: make(W, H, g).draw(c, 0, 0))
            ctx.restore()


# ------------------------------------------------------------ langit hidup
def _star_field():
    """Bintang tetap: acak biasa + pita Bimasakti diagonal yang padat."""
    rng = random.Random(7)
    stars = []
    for _ in range(200):
        stars.append((rng.randrange(0, 480), rng.randrange(0, 190),
                      rng.random(), rng.uniform(1.5, 4.0), 1.0))
    for _ in range(260):  # Bimasakti: lebih redup, berkumpul di satu pita
        x = rng.randrange(0, 480)
        y = int(20 + x * 0.32 + rng.gauss(0, 14))
        if 0 <= y < 200:
            stars.append((x, y, rng.random(), rng.uniform(0.8, 2.0), 0.4))
    return stars


_STARS = _star_field()
_STAR_COLORS = ((1.0, 1.0, 0.95), (0.80, 0.88, 1.0), (1.0, 0.90, 0.72))


def _px(ctx, x, y, w, h, color, alpha=1.0):
    """Satu persegi piksel ter-snap ke grid; dipakai bintang/langit & bake UI."""
    ctx.rectangle(snap(x), snap(y), w, h)
    C.set_source(ctx, color, alpha)
    ctx.fill()


def _sky_bands(ctx, width, top, horizon):
    """Gradien berpita pixel art + dithering kotak di tiap batas pita."""
    bands, height = 12, GROUND_Y
    step = snap(height / bands)
    colors = [tuple(a + (b - a) * (i / (bands - 1)) ** 1.4
                    for a, b in zip(top, horizon)) for i in range(bands)]
    for i, color in enumerate(colors):
        y0 = i * step
        _px(ctx, 0, y0, width, step if i < bands - 1 else height - y0 + 4,
            color)
        if i < bands - 1:  # dithering 2 baris dengan warna pita berikutnya
            for row in range(2):
                yy = y0 + step - (2 - row) * P
                for x in range((row % 2) * P, width, 2 * P):
                    ctx.rectangle(x, yy, P, P)
            C.set_source(ctx, colors[i + 1])
            ctx.fill()
    return colors, step


def _sky_color_at(colors, step, y):
    """Ambil warna pita langit untuk ketinggian y."""
    return colors[max(0, min(len(colors) - 1, int(y // step)))]


def _draw_moon(ctx, x, y, day, colors, step):
    """Bulan bercak kawah; fasenya berganti tiap hari musim (30 hari)."""
    x, y, r = snap(x), snap(y), 22
    phase = ((day + 14) % 30) / 30.0        # hari 1 dekat purnama
    lit = min(phase, 1 - phase) * 2          # 0 bulan baru .. 1 purnama
    for halo, alpha in ((40, 0.06), (30, 0.10)):
        ctx.arc(x, y, halo, 0, math.tau)
        C.set_source(ctx, (0.85, 0.90, 1.0), alpha * lit)
        ctx.fill()
    _moon_sprite().draw(ctx, x - r, y - r)
    if lit < 0.97:  # bayangan = cakram warna langit yang bergeser
        offset = snap(lit * 2.1 * r) * (-1 if phase < 0.5 else 1)
        ctx.save()
        ctx.arc(x, y, r + 1, 0, math.tau)
        ctx.clip()
        for yy in range(-r - 2, r + 2, P):
            half = math.sqrt(max(0.0, (r + 2) ** 2 - (yy + 1) ** 2))
            ctx.rectangle(snap(x + offset - half), y + yy, snap(2 * half), P)
        C.set_source(ctx, _sky_color_at(colors, step, y), 0.94)
        ctx.fill()
        ctx.restore()


@lru_cache(maxsize=1)
def _moon_sprite():
    """Sprite bulan berkawah untuk langit malam kebun."""
    s = Sprite(23, 23)
    s.disc(11, 11, 10.5, (0.96, 0.94, 0.84))
    for cx, cy, rr in ((7, 8, 2.5), (14, 6, 1.6), (13, 14, 3.0), (6, 15, 1.5),
                       (16, 11, 1.2)):
        s.disc(cx, cy, rr, (0.80, 0.80, 0.74))
    for yy in range(23):  # sisi kanan sedikit lebih gelap
        for xx in range(15, 23):
            if s.get(xx, yy) == (0.96, 0.94, 0.84):
                s.set(xx, yy, (0.90, 0.88, 0.80))
    return s


def _shooting_star(ctx, t, glow):
    """Bintang jatuh tiap ~7 detik saat malam, melesat 0,9 detik."""
    period, index = 7.0, int(t // 7.0)
    life = (t % period) / 0.9
    if glow < 0.6 or life > 1.0:
        return
    sx = 120 + hash01(index, 1) * 600
    sy = 30 + hash01(index, 2) * 90
    for i in range(10):  # kepala terang, ekor memudar
        d = life * 220 - i * 6
        if d < 0:
            break
        _px(ctx, sx + d, sy + d * 0.45, P, P, (1.0, 1.0, 0.9),
            glow * (1 - i / 10) * (1 - life * 0.6))


def draw_sky(ctx, width, camera, minute, t, day=1):
    """Langit menurut jam: gradien, bintang berkelip + Bimasakti, bintang
    jatuh, bulan berfase, matahari terbit-terbenam, awan berwarna senja.
    ctx dalam koordinat layar (world units)."""
    from game.core import clock
    top, horizon = clock.sky(minute)
    colors, step = _sky_bands(ctx, width, top, horizon)
    glow = clock.night(minute)
    if glow > 0:
        for i, (x, y, phase, speed, bright) in enumerate(_STARS):
            twinkle = 0.55 + 0.45 * math.sin(t * speed + phase * math.tau)
            alpha = glow * bright * twinkle
            color = _STAR_COLORS[i % 3]
            _px(ctx, x * P, y * P, P, P, color, alpha)
            if bright == 1.0 and phase > 0.85:  # bintang besar berkilau +
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    _px(ctx, (x + dx) * P, (y + dy) * P, P, P, color,
                        alpha * 0.5)
        _shooting_star(ctx, t, glow)
    moon_pos = clock.moon(minute)
    if moon_pos:
        _draw_moon(ctx, *moon_pos, day, colors, step)
    sun_pos = clock.sun(minute)
    if sun_pos:
        low = max(0.0, (sun_pos[1] - 220) / 140)  # 0 tinggi .. 1 cakrawala
        if low > 0:  # cahaya senja/fajar oranye di sekitar matahari
            for radius, alpha in ((70, 0.10), (46, 0.16)):
                ctx.arc(sun_pos[0], sun_pos[1], radius, 0, math.tau)
                C.set_source(ctx, (1.0, 0.55, 0.25), alpha * low)
                ctx.fill()
        draw_sun(ctx, snap(sun_pos[0]), snap(sun_pos[1]), 18)
    # Awan: digambar dalam grup lalu dikalikan warna cahaya (senja = jingga).
    ctx.push_group()
    for x, y, size in CLOUDS:
        cx = (x - camera * 0.08 + t * 2.0) % (width + 160) - 80
        draw_cloud(ctx, snap(cx), y, size)
    clouds = ctx.pop_group()
    ctx.set_source(clouds)
    ctx.paint()
    light = clock.light(minute)
    tint = tuple(l * 0.7 + h * 0.3 for l, h in zip(light, horizon))
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_MULTIPLY)
    ctx.set_source_rgb(*tint)
    ctx.mask(clouds)
    ctx.restore()


def draw_sun(ctx, x, y, radius=22):
    """Gambar matahari di langit kebun (dipanggil draw_sky)."""
    sprite = _sun_sprite(max(4, int(radius // P)))
    sprite.draw(ctx, x - sprite.w, y - sprite.h)


def draw_cloud(ctx, x, y, scale=1.0):
    """Gambar awan di langit kebun (dipanggil draw_sky)."""
    sprite = _cloud_sprite(int(x) % 7, max(0, min(2, int(round(scale)))))
    sprite.draw(ctx, x - sprite.w, y - sprite.h)


# ------------------------------------------------------------ rumput, semak
@lru_cache(maxsize=8)
def _tuft_sprite(size):
    """Sprite rumput kecil; ukuran 0..2."""
    heights = [2, 4, 3, 5, 2, 4]
    s = Sprite(8, 8)
    for i, hgt in enumerate(heights[:4 + size]):
        hgt = min(7, hgt + size)
        for y in range(8 - hgt, 8):
            s.set(1 + i, y, C.PX_GRASS_LIGHT if y == 8 - hgt else
                  (C.PX_GRASS if i % 2 else C.PX_GRASS_DARK))
    return s


def draw_grass_tuft(ctx, x, y, scale=1.0):
    """Rumpun rumput hiasan di tanah kebun (OutdoorScene)."""
    sprite = _tuft_sprite(max(0, min(2, int(scale * 2) - 1)))
    sprite.draw(ctx, x - 5 * P, y - 8 * P)


@lru_cache(maxsize=8)
def _shrub_sprite(size):
    """Sprite semak tiga gumpal daun."""
    w, h = 18 + size * 4, 11 + size * 2
    s = Sprite(w + 2, h + 2)
    for cx, cy, r in ((w * 0.3, h * 0.62, h * 0.42), (w * 0.55, h * 0.45, h * 0.5),
                      (w * 0.78, h * 0.66, h * 0.38)):
        s.disc(cx + 1, cy + 1, r, C.PX_FOREST_LIGHT)
    s.rect(2, h - 1, w - 2, 2, C.PX_FOREST_LIGHT)
    s.shade_edges(0.25, 0.3)
    for (x, y), c in list(s.px.items()):
        if hash01(x, y, 4) < 0.12:
            s.set(x, y, C.darken(c, 0.2))
    return s.outline()


def draw_shrub(ctx, x, y, scale=1.0):
    """Semak; x,y = tengah pangkal di tanah."""
    sprite = _shrub_sprite(max(0, min(2, int(round(scale * 2)) - 1)))
    sprite.draw(ctx, x - sprite.w, y - sprite.h * P + P)


# ------------------------------------------------------------- petak tanah
COMPOST = (0.24, 0.16, 0.10)
SOIL_EDGE = 3   # kolom pudar di tiap sisi agar menyatu dengan rumput
SOIL_DEPTH = 10  # baris di bawah permukaan sebelum menyatu dengan tanah latar


@lru_cache(maxsize=96)
def _plot_sprite(w, wet, fertilized, planted, seed):
    """Petak tanah tanpa outline: gundukan kecil + tanah yang memudar.

    Baris 2 = garis rumput latar (GROUND_Y). Piksel kosong memperlihatkan
    rumput/tanah latar, jadi tepi petak menyatu secara alami.
    """
    W = w + SOIL_EDGE * 2
    s = Sprite(W, SOIL_DEPTH + 2)
    dry = C.darken(C.PX_DIRT, 0.08)
    for x in range(W):
        edge = min(x, W - 1 - x)              # 0 di tepi luar
        fade = min(1.0, (edge + 1) / (SOIL_EDGE + 1))
        center = 1.0 - abs(x - (W - 1) / 2) / (W / 2)
        mound = 2 if center > 0.55 else (1 if center > 0.2 else 0)
        top = 2 - (mound if planted else 0)
        for y in range(top, SOIL_DEPTH + 2):
            r = hash01(x * 7 + seed, y * 13 + seed)
            depth = y - 2
            # Belum ditanam: tanah hanya mengintip di sela rumput.
            if not planted and y <= 4 and r > 0.45 * fade:
                continue
            # Tepi samping dan dasar putus-putus agar menyatu.
            bottom = max(0.0, (depth - 5) / 5)
            if r > fade - bottom:
                continue
            wet_here = wet and r < 1.0 - depth / 8
            base = C.PX_DIRT_WET if wet_here else dry
            color = base
            if r < 0.14:
                color = C.darken(base, 0.25)
            elif r > 0.86 * fade - bottom:
                color = C.lighten(base, 0.12)
            if planted and y == top:      # gumpalan bajakan di permukaan
                color = (C.lighten(base, 0.22) if (x + seed) % 3 == 0
                         else C.lighten(base, 0.08))
            s.set(x, y, color)
    if planted:
        for x in range(SOIL_EDGE, W - SOIL_EDGE):
            r = hash01(x + seed, 77)
            top_y = next((y for y in range(0, 4) if s.get(x, y)), None)
            if top_y is None:
                continue
            if fertilized and r < 0.45:   # remah kompos + butir pupuk
                s.set(x, top_y, COMPOST)
                if r < 0.12:
                    s.set(x, top_y, C.PX_CLOTH_WHITE)
                elif r < 0.25 and s.get(x, top_y + 1):
                    s.set(x, top_y + 1, COMPOST)
            if wet and r > 0.82:          # kilau air di permukaan basah
                s.set(x, top_y, C.PX_GLASS_LIGHT)
    return s


def draw_soil_plot(ctx, x, y, width=48, height=17, wet=False, fertilized=False,
                   planted=True, seed=0):
    """Petak tanah alami. x = kiri petak, y = puncak gundukan (rumput di y+4)."""
    sprite = _plot_sprite(max(4, int(width // P)), bool(wet), bool(fertilized),
                          bool(planted), int(seed) % 7)
    sprite.draw(ctx, x - SOIL_EDGE * P, y)


# ------------------------------------------------------------ pagar kebun
FENCE_W, FENCE_H = 146, 20  # piksel logis: 292 x 40 unit (~1,2 m)


@lru_cache(maxsize=1)
def _fence_sprite():
    """Pagar kayu: tiang bertopi, dua palang, bilah runcing, sulur."""
    W, H = FENCE_W, FENCE_H
    base = H - 1                       # baris bawah tertanam di rumput
    s = Sprite(W + 2, H + 1)
    o = 1
    for ry in (7, 13):                 # palang di belakang bilah
        s.rect(o, ry, W, 2, C.PX_WOOD_DARK)
        s.rect(o, ry, W, 1, C.PX_WOOD)
    posts = range(0, W - 3, 36)
    for x in range(2, W - 2, 4):       # bilah runcing, tinggi sedikit acak
        if any(p - 1 <= x <= p + 4 for p in posts):
            continue
        top = 3 + int(hash01(x, 41) * 2)
        s.set(o + x + 1, top, C.PX_WOOD_LIGHT)
        s.rect(o + x, top + 1, 3, base - top, C.PX_WOOD)
        s.rect(o + x, top + 1, 1, base - top, C.PX_WOOD_LIGHT)
        s.rect(o + x + 2, top + 1, 1, base - top, C.PX_WOOD_DARK)
        s.set(o + x + 1, 9, C.PX_METAL_DARK)   # paku ke palang
        s.set(o + x + 1, 14, C.PX_METAL_DARK)
        if hash01(x, 43) < 0.3:                # serat kayu / lapuk
            s.set(o + x + 1, top + 4 + int(hash01(x, 44) * 6),
                  C.PX_WOOD_DARK)
    for p in list(posts) + [W - 4]:    # tiang + topi
        s.rect(o + p, 2, 4, base - 1, C.PX_WOOD_DARK)
        s.rect(o + p + 1, 2, 1, base - 1, C.PX_WOOD)
        s.rect(o + p - 1, 1, 6, 2, C.PX_WOOD)
        s.rect(o + p - 1, 1, 6, 1, C.PX_WOOD_LIGHT)
    s.outline()
    for p in (36, 108):                # sulur hijau merambat di tiang
        for y in range(4, base):
            dx = int(1.5 * math.sin(y * 0.9 + p))
            s.set(o + p + 1 + dx, y, C.PX_GRASS_DARK)
            if y % 3 == 0:
                s.set(o + p + 3 + dx, y, C.PX_GRASS)
                s.set(o + p + dx, y - 1, C.PX_GRASS_LIGHT)
        s.set(o + p + 3, 5, C.FLOWER_CENTER)
    for x in range(W + 2):             # rumput menutup kaki pagar
        if hash01(x, 45) < 0.6:
            s.set(x, H, C.PX_GRASS)
            if hash01(x, 46) < 0.35:
                s.set(x, H - 1, C.PX_GRASS_LIGHT)
    return s


def _garden_fence_art(ctx):
    """Sumber bake ``garden_fence.png``; titik acuan = kiri pada GROUND_Y."""
    _fence_sprite().draw(ctx, -P, -FENCE_H * P)


def draw_garden_fence(ctx, x, ground_y=GROUND_Y):
    """Pagar kebun (PNG); x = kiri, ground_y = garis rumput."""
    draw_png(ctx, "garden_fence", x, ground_y)


# ---------------------------------------------------------- tanaman kopi
def coffee_berry_color(ripeness=1.0):
    """Menghasilkan warna RGB buah dari hijau ke kuning lalu merah."""
    t = max(0.0, min(1.0, float(ripeness)))
    stops = [(0.0, (.20, .53, .13)), (.5, (.91, .66, .12)), (1.0, (.76, .08, .07))]
    for i in range(len(stops) - 1):
        a, ca = stops[i]
        b, cb = stops[i + 1]
        if a <= t <= b:
            f = (t - a) / (b - a)
            return tuple(ca[j] + (cb[j] - ca[j]) * f for j in range(3))
    return stops[-1][1]


def draw_leaf(ctx, x, y, angle=0.0, size=12, color=None):
    """Daun piksel kecil; x,y adalah pangkal daun, arah dari tanda cos(angle)."""
    s = Sprite(5, 3)
    s.rows(0, 0, [".ll..", "lllll", "..ll."], {"l": color or C.LEAF_HEALTHY})
    ctx.save()
    ctx.translate(x, y)
    if math.cos(angle) < 0:
        ctx.scale(-1, 1)
    s.draw(ctx, 0, -P)
    ctx.restore()


def draw_coffee_berry(ctx, x, y, ripeness=1.0, size=4):
    """Satu ceri kopi; warna hijau→merah mengikuti ripeness (di pohon kopi)."""
    color = coffee_berry_color(ripeness)
    k = P if size < 5 else 2 * P
    ctx.save()
    C.set_source(ctx, C.darken(color, 0.3))
    ctx.rectangle(x - k, y - k + P, 2 * k, k)
    ctx.fill()
    C.set_source(ctx, color)
    ctx.rectangle(x - k, y - k, 2 * k, k)
    ctx.fill()
    C.set_source(ctx, C.lighten(color, 0.4))
    ctx.rectangle(x - k, y - k, P, P)
    ctx.fill()
    ctx.restore()


def draw_coffee_flower(ctx, x, y, size=3.2):
    """Bunga kopi putih kecil. Belum dipakai scene; cadangan tahap berbunga."""
    ctx.save()
    C.set_source(ctx, C.FLOWER_PETAL)
    ctx.rectangle(x - P, y, 3 * P, P)
    ctx.rectangle(x, y - P, P, 3 * P)
    ctx.fill()
    C.set_source(ctx, C.FLOWER_CENTER)
    ctx.rectangle(x, y, P, P)
    ctx.fill()
    ctx.restore()


@lru_cache(maxsize=64)
def _tree_sprite(stage, ripeness, seed):
    """Sprite pohon kopi per tahap tumbuh (0..4) lengkap dengan ceri."""
    rng = random.Random(seed)
    W, H, cx, base = 30, 36, 15, 34
    s = Sprite(W, H)
    canopy = Sprite(W, H)
    leaf = C.LEAF_HEALTHY
    bark, bark_light = C.TRUNK_DARK, C.TRUNK_LIGHT
    if stage == 0:
        s.rect(cx, base - 4, 1, 4, C.LEAF_HEALTHY)
        canopy.rows(cx - 3, base - 6, ["ll....", "lll.ll", "..llll"],
                    {"l": C.LEAF_LIGHT})
    else:
        trunk_h = (0, 11, 18, 22)[stage]
        width = 1 if stage == 1 else 2
        s.rect(cx, base - trunk_h, width, trunk_h, bark)
        s.rect(cx, base - trunk_h, 1, trunk_h, bark_light)
        if stage == 3:
            s.set(cx - 1, base - 1, bark)
            s.set(cx + 2, base - 1, bark)
        tips = []
        for i in range((0, 2, 4, 5)[stage]):
            side = -1 if i % 2 == 0 else 1
            ty = base - trunk_h * (0.45 + 0.13 * (i // 2)) - rng.randint(0, 2)
            tx = cx + side * (4 + stage + rng.randint(0, 2))
            s.line(cx, int(ty + 3), int(tx), int(ty), bark)
            tips.append((tx, ty))
        tips.append((cx + 0.5, base - trunk_h - 1))
        radius = (0, 2.6, 3.6, 4.6)[stage]
        for tx, ty in tips:
            canopy.disc(tx + 0.5, ty - 0.5, radius + rng.uniform(-0.4, 0.5),
                        leaf)
        canopy.shade_edges(0.3, 0.3)
        for (x, y), c in list(canopy.px.items()):
            if hash01(x, y, seed) < 0.12:
                canopy.set(x, y, C.LEAF_VEIN)
    for key, color in canopy.px.items():
        s.px[key] = color
    if stage >= 2:
        leaves = [k for k in canopy.px]
        rng.shuffle(leaves)
        for (x, y) in leaves[: 7 if stage == 2 else 3]:
            s.set(x, y, C.FLOWER_PETAL)
    if stage == 3:
        berry = coffee_berry_color(ripeness)
        leaves = sorted(canopy.px, key=lambda k: hash01(k[0], k[1], seed + 1))
        for (x, y) in leaves[:11]:
            s.set(x, y, berry)
            s.set(x + 1, y, berry)
            s.set(x, y + 1, C.darken(berry, 0.35))
            s.set(x + 1, y + 1, berry)
    return s.outline()


def draw_coffee_tree(ctx, x, y, stage=3, ripeness=1.0, scale=1.0, seed=7):
    """Pohon kopi pixel 4 tahap. x,y adalah titik tengah pangkal batang."""
    stage = max(0, min(3, int(stage)))
    sprite = _tree_sprite(stage, round(max(0.0, min(1.0, ripeness)), 1), seed)
    k = P * max(1, round(scale / 0.7))
    ctx.save()
    ctx.translate(x - 15 * k, y - 35 * k)
    sprite.draw(ctx, 0, 0, k)
    ctx.restore()


# ----------------------------------------------------------------- petani
_FARMER_TOP = [
    "....hhhh....",
    "...hhhhhh...",
    "...bbbbbb...",
    ".HHhhhhhhhhh",
    "...rrsssss..",
    "...rrssses..",
    "...rsssssss.",
    "....sssSS...",
    ".....SSS....",
    "...cccccc...",
    "..cccccccc..",
    "..Cccccccc..",
    "..Cccccccc..",
    "..sccccccs..",
    "...wwwwww...",
    "...pppppp...",
]
_FARMER_PALETTE = {
    "h": C.PX_HAT, "H": C.PX_HAT_DARK, "b": C.PX_HAT_DARK, "r": C.PX_HAIR,
    "s": C.PX_SKIN, "S": C.PX_SKIN_DARK, "e": C.PX_EYE, "c": C.PX_SHIRT,
    "C": C.PX_SHIRT_DARK, "w": C.PX_BOOTS, "p": C.PX_PANTS,
}
_WALK = ((0, 0), (-1, 1), (0, 0), (1, -1))


@lru_cache(maxsize=16)
def _farmer_sprite(frame, watering):
    """Sprite petani: 4 frame jalan + pose menyiram."""
    s = Sprite(16, 25)
    ox, oy = 2, 1
    back, front = _WALK[frame % 4]
    for leg, (dx, pants) in enumerate(((back, C.PX_PANTS_DARK),
                                       (front, C.PX_PANTS))):
        lx = ox + 3 + leg * 3 + dx
        lift = 1 if (frame % 2 and leg == 1) else 0
        s.rect(lx, oy + 16, 3, 4 - lift, pants)
        s.rect(lx, oy + 20 - lift, 3, 2, C.PX_BOOTS)
        s.set(lx + 3, oy + 21 - lift, C.PX_BOOTS)
    s.rows(ox, oy, _FARMER_TOP, _FARMER_PALETTE)
    if watering:
        s.rows(ox + 9, oy + 10, [".mm..", "mmmm.", "mmmmm", "mmm.."],
               {"m": C.PX_METAL})
        s.set(ox + 13, oy + 9, C.PX_GLASS)
    return s.outline()


def draw_farmer(ctx, x, y, scale=1.0, watering=False, frame=0):
    """Petani pixel (caping, kemeja biru). x,y adalah titik tengah kaki.

    ``frame`` 0..3 = siklus jalan; menghadap kanan (cermin via skala -1).
    """
    sprite = _farmer_sprite(int(frame) % 4, bool(watering))
    k = P * _k(scale)
    ctx.save()
    ctx.translate(x - 8 * k, y - 24 * k)
    sprite.draw(ctx, 0, 0, k)
    ctx.restore()


# ----------------------------------------------------------------- rumah
def _window(s, x, y, w, h):
    """Jendela kayu berkaca pada sprite rumah kebun."""
    s.rect(x, y, w, h, C.PX_WOOD_DARK)
    s.rect(x + 1, y + 1, w - 2, h - 2, C.PX_GLASS)
    for i in range(3):
        s.set(x + 2 + i, y + h - 3 - i, C.PX_GLASS_LIGHT)
    s.rect(x + w // 2, y + 1, 1, h - 2, C.PX_WOOD_DARK)
    s.rect(x + 1, y + h // 2, w - 2, 1, C.PX_WOOD_DARK)
    s.rect(x - 1, y + h, w + 2, 1, C.PX_WOOD_LIGHT)


@lru_cache(maxsize=2)
def _house_sprite():
    """Sprite rumah petani tampak luar (dinding papan, atap, pintu)."""
    s = Sprite(58, 60)
    o = 1
    planks(s, o + 3, o + 18, 50, 36, C.PX_WOOD, C.PX_WOOD_LIGHT,
           C.PX_WOOD_DARK, ph=4, seed=3)
    s.rect(o + 3, o + 18, 2, 36, C.PX_WOOD_DARK)
    s.rect(o + 51, o + 18, 2, 36, C.PX_WOOD_DARK)
    s.rect(o + 2, o + 18, 52, 2, C.PX_WOOD_DARK)
    bricks(s, o + 2, o + 54, 52, 4, C.PX_STONE, C.PX_STONE_LIGHT,
           C.PX_STONE_DARK, bw=6, bh=2)
    for wx in (8, 38):
        _window(s, o + wx, o + 26, 10, 10)
    # Pintu.
    s.rect(o + 23, o + 38, 10, 20, C.PX_WOOD_DARK)
    planks(s, o + 24, o + 39, 8, 19, C.PX_WOOD, C.PX_WOOD_LIGHT,
           C.PX_WOOD_DARK, ph=3, seed=8, vertical=True)
    s.set(o + 30, o + 48, C.PX_GOLD)
    # Cerobong (di belakang atap) lalu atap genteng berundak.
    bricks(s, o + 39, o + 2, 5, 12, C.PX_STONE, C.PX_STONE_LIGHT,
           C.PX_STONE_DARK, bw=5, bh=2)
    for r in range(18):
        half = min(28, 5 + r * 1.5)
        for x in range(int(28 - half), int(28 + half)):
            if r % 3 == 2:
                color = C.PX_ROOF_DARK
            elif r % 3 == 0 and (x + r) % 4 == 0:
                color = C.PX_ROOF_LIGHT
            else:
                color = C.PX_ROOF
            s.set(o + x, o + r, color)
    return s.outline()


def _house_art(ctx):
    """Sumber bake ``house.png``."""
    _house_sprite().draw(ctx, -6, -16)


def draw_house(ctx, x, y, scale=1.0):
    """Rumah kayu petani (PNG). Lantai di y+102."""
    draw_png(ctx, "house", x, y)


# ----------------------------------------------------------- karung kopi
@lru_cache(maxsize=16)
def _sack_sprite(fill):
    """Sprite karung goni kopi; tinggi mengikuti fill 0..1."""
    body = 11 + round(7 * fill)
    s = Sprite(16, body + 4)
    top = 1
    s.rect(5, top, 6, 2, C.PX_BURLAP)
    s.rect(4, top + 2, 8, 1, C.SACK_ROPE)
    for row in range(body - 3):
        half = min(6, 4 + row)
        for x in range(8 - half, 8 + half):
            s.set(x, top + 3 + row, C.PX_BURLAP)
    for (x, y) in list(s.px):
        if s.get(x, y) == C.PX_BURLAP and hash01(x, y, 2) < 0.18:
            s.set(x, y, C.PX_BURLAP_DARK)
    s.rect(6, top + body - 6, 4, 2, C.BEAN_MEDIUM)
    s.shade_edges(0.15, 0.25)
    return s.outline()


def draw_coffee_sack(ctx, x, y, scale=1.0, fill_level=1.0):
    """Karung goni kopi; fill_level 0..1 mengatur tinggi. Dasar di y+36."""
    sprite = _sack_sprite(round(max(0.0, min(1.0, float(fill_level))), 1))
    sprite.draw(ctx, x - P, y + (22 - sprite.h) * P)


# ------------------------------------------------------------------- kios
@lru_cache(maxsize=2)
def _kiosk_sprite():
    """Sprite stand/kios jual kopi di kebun."""
    s = Sprite(62, 64)
    o = 1
    s.rect(o + 14, o + 0, 32, 10, C.PX_WOOD_DARK)
    s.rect(o + 15, o + 1, 30, 8, C.PX_WALL_WOOD)
    s.rect(o + 2, o + 10, 2, 52, C.PX_WOOD_DARK)
    s.rect(o + 56, o + 10, 2, 52, C.PX_WOOD_DARK)
    planks(s, o + 4, o + 22, 52, 24, C.PX_WALL_WOOD,
           C.lighten(C.PX_WALL_WOOD, 0.1), C.PX_WALL_WOOD_DARK, ph=4, seed=6)
    # Kanopi bergaris dan tepi bergelombang.
    s.rect(o + 0, o + 10, 60, 2, C.PX_ROOF_DARK)
    for x in range(60):
        color = C.PX_CLOTH_RED if (x // 4) % 2 == 0 else C.PX_CLOTH_WHITE
        s.rect(o + x, o + 12, 1, 8, color)
        if x % 4 in (1, 2):
            s.rect(o + x, o + 20, 1, 2, color)
    # Rak dan toples biji kopi.
    s.rect(o + 6, o + 33, 48, 1, C.PX_WOOD_LIGHT)
    for i, roast in enumerate((0.0, 0.33, 0.66, 1.0)):
        jx = o + 9 + i * 8
        s.rect(jx, o + 28, 4, 5, C.PX_GLASS)
        s.rect(jx, o + 30, 4, 3, C.bean_color(roast))
        s.rect(jx, o + 27, 4, 1, C.PX_WOOD_DARK)
    # Meja depan.
    s.rect(o + 0, o + 46, 60, 2, C.PX_WOOD_LIGHT)
    planks(s, o + 2, o + 48, 56, 14, C.PX_WOOD, C.PX_WOOD_LIGHT,
           C.PX_WOOD_DARK, ph=4, seed=9, vertical=True)
    s.rows(o + 26, o + 51, [".wwwww.", ".wbbbww", ".wwwwww", "..www.."],
           {"w": C.PX_CLOTH_WHITE, "b": C.BEAN_DARK})
    # Cangkir beruap di meja.
    s.rows(o + 44, o + 39, [".g.g.", "g.g..", "wwww.", "wbbww", ".ww.."],
           {"w": C.PX_CLOTH_WHITE, "b": C.BEAN_MEDIUM, "g": C.PX_CLOUD_SHADE})
    return s.outline()


def _kiosk_art(ctx):
    """Sumber bake ``kiosk.png``."""
    _kiosk_sprite().draw(ctx, -6, -4)
    text(ctx, 56, 14, "KOPI", C.PX_GOLD, align="center")


def draw_kiosk(ctx, x, y, scale=1.0):
    """Kios kopi (PNG): kanopi, papan nama, rak toples. Dasar di y+122."""
    draw_png(ctx, "kiosk", x, y)


def draw_steaming_cup(ctx, x, y, scale=1.0):
    """Cangkir kopi beruap mini. Belum dipakai scene (cadangan ikon)."""
    s = Sprite(7, 7)
    s.rows(1, 0, [".g.g.", "g.g..", "wwww.", "wbbww", ".ww.."],
           {"w": C.PX_CLOTH_WHITE, "b": C.BEAN_MEDIUM, "g": C.PX_CLOUD_SHADE})
    s.draw(ctx, x - 3 * P, y - 6 * P)


# ---------------------------------------------------------- panel UI demo
def _panel(ctx, x, y, w, h, fill, edge=C.PX_OUTLINE):
    """Kotak panel UI berbingkai; dasar panel demo di bawah."""
    block(ctx, x, y, w, h, fill, True, 1.0, edge)


def draw_saldo_panel(ctx, x=15, y=14, saldo=0, label="Saldo"):
    """Panel saldo contoh (demo Bagian C, tools/demo_farm.py)."""
    _panel(ctx, x, y, 162, 36, C.UI_GOLD)
    text(ctx, x + 12, y + 15, label, C.UI_TEXT, size=12)
    text(ctx, x + 12, y + 30, f"Rp {int(saldo):,}".replace(',', '.'), C.UI_TEXT, size=12)


def draw_date_panel(ctx, x=390, y=10, month="Juli", day=14):
    """Panel bulan/hari contoh (demo Bagian C)."""
    _panel(ctx, x, y, 180, 36, C.UI_PANEL_HEADER, C.UI_GOLD)
    text(ctx, x + 90, y + 23, f"{month} - Hari {day}", C.UI_TEXT_LIGHT,
         align="center")


def draw_weather_panel(ctx, x=733, y=12, region="Jember", month="Juli", rainfall="contoh", temperature="contoh", source="DUMMY - bukan data nyata"):
    """Panel cuaca wilayah contoh (demo Bagian C)."""
    _panel(ctx, x, y, 212, 84, C.UI_PANEL)
    _panel(ctx, x, y, 212, 26, C.UI_PANEL_HEADER)
    text(ctx, x + 10, y + 18, f"{region} - {month}", C.UI_TEXT_LIGHT, size=12)
    text(ctx, x + 10, y + 42, "Curah hujan", C.UI_MUTED, size=12)
    text(ctx, x + 200, y + 42, rainfall, C.UI_TEXT, align="right", size=12)
    text(ctx, x + 10, y + 60, "Suhu", C.UI_MUTED, size=12)
    text(ctx, x + 200, y + 60, temperature, C.UI_TEXT, align="right", size=12)
    text(ctx, x + 10, y + 77, source, C.UI_ACCENT, size=12)


def draw_zone_badge(ctx, x, y, number, label):
    """Label bernomor zona di gambar demo kebun."""
    width = 24 + len(str(label)) * 8
    _panel(ctx, x, y, width, 20, C.UI_PANEL_HEADER, C.UI_GOLD)
    text(ctx, x + 8, y + 15, f"{number} {label}", C.UI_TEXT_LIGHT, size=12)


def draw_action_button(ctx, x, y, label, detail, color, width=150):
    """Tombol aksi berikon warna (demo Bagian C)."""
    _panel(ctx, x, y, width, 36, C.UI_PANEL_HEADER, C.UI_GOLD)
    _panel(ctx, x + 6, y + 6, 24, 24, color)
    text(ctx, x + 38, y + 16, label, C.UI_TEXT_LIGHT, size=12)
    text(ctx, x + 38, y + 30, detail, C.UI_GOLD, size=12)


def draw_tooltip(ctx, x, y, text_value="[Spasi] Siram"):
    """Kotak tooltip kecil, mis. '[Spasi] Siram' (demo Bagian C)."""
    width = 16 + len(text_value) * 8
    _panel(ctx, x, y, width, 22, C.UI_PANEL)
    text(ctx, x + 8, y + 16, text_value, C.UI_TEXT, size=12)


def draw_garden_row(ctx, x, y, stages=None, wet_indices=(), fertilized_indices=(), ripeness=1.0, spacing=52):
    """Contoh deret petak."""
    stages = stages or [0, 1, 2, 3, 3, 2, 1, 3, 2]
    for i, stage in enumerate(stages):
        px = x + i * spacing
        draw_soil_plot(ctx, px, y, 48, 17, i in wet_indices, i in fertilized_indices)
        if stage > 0:
            draw_coffee_tree(ctx, px + 24, y + 2, stage, ripeness, .62, seed=100 + i)


def draw_garden_grid(ctx, x, y, stages=None, wet_cells=(), fertilized_cells=(),
                     ripeness=1.0, cell_width=62, cell_height=70, tree_scale=0.72):
    """Menggambar kebun 3x3. x,y adalah sudut kiri-atas grid.

    stages berisi 9 angka (0-3) urut kiri-ke-kanan, atas-ke-bawah.
    wet_cells dan fertilized_cells berisi indeks 0-8.
    """
    stages = list(stages) if stages is not None else [0, 1, 2, 3, 3, 2, 1, 2, 3]
    if len(stages) != 9:
        raise ValueError("stages untuk kebun 3x3 harus berisi tepat 9 angka")
    for index, stage in enumerate(stages):
        row, col = divmod(index, 3)
        px = x + col * cell_width
        py = y + row * cell_height
        draw_soil_plot(ctx, px, py + cell_height - 17, 48, 17,
                       wet=index in wet_cells, fertilized=index in fertilized_cells)
        draw_coffee_tree(ctx, px + 24, py + cell_height - 16, stage,
                         ripeness, tree_scale, seed=300 + index)


def draw_ui_demo(ctx, saldo=0, month="Juli", day=14, region="Jember"):
    """Gambar panel UI contoh sesuai mockup. Nilai dapat diganti oleh Bagian A."""
    draw_saldo_panel(ctx, 15, 14, saldo)
    draw_date_panel(ctx, 390, 10, month, day)
    draw_weather_panel(ctx, 733, 12, region, month, "contoh", "contoh")
    draw_action_button(ctx, 170, 496, "Siram", "Air 80%", (.25, .60, .88), 150)
    draw_action_button(ctx, 335, 496, "Pupuk", "Stok 3", (.42, .66, .22), 150)
    draw_action_button(ctx, 500, 496, "Panen", "Ceri 12", (.78, .08, .10), 150)
    draw_action_button(ctx, 665, 496, "Jual", "Karung 4", (.95, .65, .12), 150)


# Alias nama fungsi yang mudah dipanggil oleh kode tim.
gambar_daun = draw_leaf
gambar_buah_kopi = draw_coffee_berry
gambar_pohon_kopi = draw_coffee_tree
gambar_petak = draw_soil_plot
gambar_rumah = draw_house
gambar_kios = draw_kiosk
gambar_karung = draw_coffee_sack
