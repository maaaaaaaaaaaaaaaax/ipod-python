from PIL import ImageDraw

from ipod.ui.canvas import fit, font, new_canvas, upscale


def test_canvas_is_one_bit_160x128_and_white():
    canvas = new_canvas()

    assert canvas.mode == "1"
    assert canvas.size == (160, 128)
    assert canvas.getextrema() == (255, 255)


def test_upscale_turns_each_pixel_into_a_3x3_block():
    canvas = new_canvas()
    canvas.putpixel((1, 2), 0)

    image = upscale(canvas)

    assert image.size == (480, 384)
    assert image.mode == "1"
    for x in range(3, 6):
        for y in range(6, 9):
            assert image.getpixel((x, y)) == 0
    assert image.getpixel((2, 6)) == 255
    assert image.getpixel((6, 6)) == 255
    assert image.getpixel((3, 9)) == 255


def test_text_is_pure_black_and_white():
    canvas = new_canvas()
    draw = ImageDraw.Draw(canvas)
    draw.fontmode = "1"
    draw.text((0, 0), "Playlists", font=font(), fill=0)

    colors = canvas.convert("L").getcolors()

    assert colors is not None
    assert {color for _, color in colors} == {0, 255}


def test_font_pixel_is_one_canvas_pixel():
    stem = font().getmask("l")

    assert stem.getbbox() == (0, 0, 2, 9)


def test_fit_keeps_short_text():
    assert fit("Songs", 100) == "Songs"


def test_fit_truncates_long_text_with_dots():
    text = fit("Youth of the Nation and a very long title", 100)

    assert text.endswith("...")
    assert font().getlength(text) <= 100
    assert text.startswith("Youth of")
