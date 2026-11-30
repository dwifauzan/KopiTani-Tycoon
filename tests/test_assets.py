import cairo
from assets_c.assets import *


def test_draw_functions():
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 960, 540)
    ctx = cairo.Context(surface)
    draw_background(ctx, 960, 540)
    draw_soil_plot(ctx, 10, 100, wet=True, fertilized=True)
    for stage in range(4):
        draw_coffee_tree(ctx, 100 + stage*80, 180, stage, .75, .8, seed=stage)
    draw_farmer(ctx, 450, 200, .8, True)
    draw_house(ctx, 500, 100)
    draw_kiosk(ctx, 700, 100)
    draw_coffee_sack(ctx, 850, 100, .8, .6)
    draw_ui_demo(ctx)
    surface.flush()
    assert surface.get_width() == 960


def test_berry_color_endpoints():
    assert coffee_berry_color(0) == (0.20, 0.53, 0.13)
    assert all(abs(a-b) < 1e-9 for a,b in zip(coffee_berry_color(1), (0.76, 0.08, 0.07)))
    assert coffee_berry_color(-5) == coffee_berry_color(0)
    assert coffee_berry_color(5) == coffee_berry_color(1)


def test_tree_stage_bounds():
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 100, 100)
    ctx = cairo.Context(surface)
    draw_coffee_tree(ctx, 50, 90, -1)
    draw_coffee_tree(ctx, 50, 90, 99)
