"""이미지·숫자 출력과 버튼 메뉴.  (pico2d Font.draw는 호출마다 텍스처가 쌓여 쓰지 않음)"""
from pico2d import (SDL_KEYDOWN, SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN,
                    SDLK_UP, SDLK_DOWN, SDLK_LEFT, SDLK_RIGHT, SDLK_w, SDLK_s, SDLK_a, SDLK_d,
                    SDLK_RETURN, SDLK_SPACE, SDLK_KP_ENTER)

import assets
import config
import sound

GLYPHS = '0123456789+−×÷/:%'
CELL_W, CELL_H = 40, 56
CONFIRM_KEYS = (SDLK_RETURN, SDLK_KP_ENTER, SDLK_SPACE)


def text(s, x, y, h=32, color='white', align='center', alpha=1.0):
    img = assets.image('digits_%s.png' % color)
    adv = h * 0.6
    gw = h * CELL_W / CELL_H
    total = adv * len(s)
    if align == 'center':
        cx = x - total / 2 + adv / 2
    elif align == 'left':
        cx = x + adv / 2
    else:
        cx = x - total + adv / 2
    if alpha < 1.0:
        img.opacify(alpha)
    for ch in s:
        i = GLYPHS.find(ch)
        if i >= 0:
            img.clip_draw(i * CELL_W, 0, CELL_W, CELL_H, cx, y, gw, h)
        cx += adv
    if alpha < 1.0:
        img.opacify(1.0)


def draw_img(name, x, y, w=None, h=None, alpha=1.0):
    img = assets.image(name)
    if alpha < 1.0:
        img.opacify(alpha)
    if w is None:
        img.draw(x, y)
    else:
        img.draw(x, y, w, h)
    if alpha < 1.0:
        img.opacify(1.0)


def mouse_pos(e):
    """SDL 마우스 좌표(위가 0)를 pico2d 캔버스 좌표(아래가 0)로 바꾼다."""
    return e.x, config.H - 1 - e.y


# ---------------------------------------------------------------- 버튼 메뉴
class Button:
    def __init__(self, key, x, y, w=300, h=54, label=None, enabled=True):
        self.key = key
        self.x, self.y, self.w, self.h = x, y, w, h
        self.label = label
        self.enabled = enabled

    def contains(self, px, py):
        return abs(px - self.x) <= self.w / 2 and abs(py - self.y) <= self.h / 2

    def draw(self, selected):
        k = 1.05 if selected else 1.0
        image = 'btn_sel.png' if selected else 'btn.png'
        draw_img(image, self.x, self.y, self.w * k, self.h * k, alpha=1.0 if self.enabled else 0.45)
        if self.label:
            draw_img(self.label, self.x, self.y, alpha=1.0 if self.enabled else 0.45)


class Menu:
    """방향키/WASD로 고르고 Enter·Space로 선택, 마우스를 올리거나 클릭해도 된다."""

    def __init__(self, buttons, selected=0, columns=1):
        self.buttons = buttons
        self.index = selected
        self.columns = columns

    def selected(self):
        return self.buttons[self.index]

    def move(self, step):
        i = self.index + step
        if self.columns == 1:
            i %= len(self.buttons)
        elif not 0 <= i < len(self.buttons):
            return
        self.index = i
        sound.play('select')

    def handle(self, e):
        """선택(결정)된 버튼의 key를 돌려준다. 없으면 None."""
        if e.type == SDL_KEYDOWN:
            if e.key in (SDLK_UP, SDLK_w):
                self.move(-self.columns)
            elif e.key in (SDLK_DOWN, SDLK_s):
                self.move(self.columns)
            elif e.key in (SDLK_LEFT, SDLK_a):
                self.move(-1)
            elif e.key in (SDLK_RIGHT, SDLK_d):
                self.move(1)
            elif e.key in CONFIRM_KEYS:
                return self.choose(self.selected())
        elif e.type in (SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN):
            px, py = mouse_pos(e)
            for i, b in enumerate(self.buttons):
                if b.contains(px, py):
                    if i != self.index:
                        self.index = i
                        sound.play('select')
                    if e.type == SDL_MOUSEBUTTONDOWN and e.button == 1:
                        return self.choose(b)
        return None

    def choose(self, button):
        if not button.enabled:
            sound.play('deny')
            return None
        sound.play('select')
        return button.key

    def draw(self):
        for i, b in enumerate(self.buttons):
            b.draw(i == self.index)
