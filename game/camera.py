"""카메라: 세계를 넓게 그린 다음 줄이고 뒤틀어서 화면에 옮긴다. (최종 보스 2페이즈)

zoom 이 1보다 작아지면 모든 것이 작게 보이고, 위쪽으로 더 먼 곳까지 보여 다리가 길어진다.
게임 로직은 화면 위쪽 끝을 config.H 대신 view_h() 로 판단한다.
"""
import math

import pico2d.pico2d as pico_core
import sdl2

import assets
import bridge_tiles
import config
import game_world
import ui

MIN_ZOOM = 0.72
STRIP = 8                   # 뒤틀림을 줄 때 화면을 자르는 가로 띠의 높이

zoom = 1.0
wave = 0.0                  # 계속 유지되는 뒤틀림 세기(px)
theme = 'night'             # 줄어든 화면 양옆에 그릴 바다의 배경 종류
_time = 0.0
_pulse = _pulse_t = _pulse_len = 0.0
_texture = None
_supported = None


def reset(stage_theme='night'):
    global zoom, wave, theme, _pulse, _pulse_t
    zoom, wave, theme = 1.0, 0.0, stage_theme
    _pulse = _pulse_t = 0.0


def view_h():
    """세계 좌표로 화면에 보이는 높이."""
    return config.H / zoom


def to_world_x(screen_x):
    """화면의 x(마우스 위치) → 세계 좌표의 x."""
    return (screen_x - config.W * (1.0 - zoom) / 2) / zoom


def _target():
    """세계를 그려 둘 텍스처. 그래픽 장치가 지원하지 않으면 None."""
    global _texture, _supported
    if _supported is None:
        _supported = False
        if sdl2.SDL_RenderTargetSupported(pico_core.renderer):
            _texture = sdl2.SDL_CreateTexture(pico_core.renderer, sdl2.SDL_PIXELFORMAT_RGBA8888,
                                              sdl2.SDL_TEXTUREACCESS_TARGET,
                                              config.W, int(config.H / MIN_ZOOM) + 2)
            _supported = bool(_texture)
    return _texture if _supported else None


def set_zoom(value):
    global zoom
    zoom = max(MIN_ZOOM, min(1.0, value)) if _target() else 1.0


def pulse(strength, seconds=0.5):
    """잠깐 화면을 뒤튼다."""
    global _pulse, _pulse_t, _pulse_len
    _pulse, _pulse_t, _pulse_len = strength, seconds, seconds


def update(dt):
    global _time, _pulse_t
    _time += dt
    _pulse_t = max(0.0, _pulse_t - dt)


def _amplitude():
    return wave + (_pulse * _pulse_t / _pulse_len if _pulse_t > 0 else 0.0)


def render_scene():
    """게임 장면 전체를 그린다. (세계 → 줌·뒤틀림, 그 위에 UI)"""
    amp = _amplitude()
    texture = _target() if zoom < 0.999 or amp > 0.5 else None
    if texture is None:
        game_world.render()
        return
    renderer = pico_core.renderer
    world_h = int(round(view_h()))
    sdl2.SDL_SetRenderTarget(renderer, texture)
    pico_core.canvas_height = world_h               # pico2d 의 y 좌표 기준을 넓어진 세계에 맞춘다
    try:
        sdl2.SDL_RenderClear(renderer)
        game_world.render(screen=False)
    finally:
        pico_core.canvas_height = config.H
        sdl2.SDL_SetRenderTarget(renderer, None)

    _draw_sea()
    width = config.W * zoom
    left = (config.W - width) / 2
    strip = STRIP if amp > 0.5 else config.H        # 뒤틀림이 없으면 한 번에 옮긴다
    for y in range(0, config.H, strip):             # 가로 띠마다 좌우로 흔들어 옮긴다
        h = min(strip, config.H - y)
        src_y = int(y * world_h / config.H)
        src_h = max(1, int((y + h) * world_h / config.H) - src_y)
        shift = amp * math.sin(y * 0.028 + _time * 11)
        w = width * (1.0 + amp * 0.0016 * math.sin(y * 0.017 - _time * 7))
        sdl2.SDL_RenderCopy(renderer, texture, sdl2.SDL_Rect(0, src_y, config.W, src_h),
                            sdl2.SDL_Rect(int(left + shift - (w - width) / 2), y, int(w) + 1, h))
    tint = 0.12 * (1.0 - zoom) / (1.0 - MIN_ZOOM)
    if tint > 0:
        ui.draw_img('px_purple.png', config.W / 2, config.H / 2, config.W, config.H, alpha=tint)
    game_world.render(screen=True)


def _draw_sea():
    """줄어든 화면의 양옆 빈 곳은 바다로 채운다."""
    image = assets.image(bridge_tiles.THEMES[theme])
    sea_w, tile_h = bridge_tiles.SEA_W, bridge_tiles.TILE_H
    w, h = sea_w * zoom, tile_h * zoom
    side = config.W * (1.0 - zoom) / 2 + 50
    off = (game_world.distance * zoom) % h
    for i in range(int(side // w) + 1):
        for x in (w / 2 + i * w, config.W - w / 2 - i * w):
            y = -off
            while y < config.H:
                image.clip_draw(0, 0, sea_w, tile_h, x, y + h / 2, w + 1, h + 1)
                y += h
