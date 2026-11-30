"""이펙트: 터지는 링(pop), 떠오르는 숫자(text), 화면 번쩍임(flash), 배너,
쓰러지는 병사(fallen), 쓰러지는 적(corpse)."""
import math
import random

import assets
import config
import game_framework
import game_world
import ui

LIMIT = 90          # 이펙트가 너무 많아지면 장식용 이펙트는 건너뛴다


class Fx:
    def __init__(self, kind, x, y, life=0.4, **kw):
        self.kind = kind
        self.x, self.y = x, y
        self.life = self.max_life = life
        self.kw = kw
        self.screen = kind in ('flash', 'banner')     # 화면 전체 효과는 카메라 줌과 무관

    def update(self):
        self.life -= game_framework.frame_time
        if self.life <= 0:
            game_world.remove_object(self)

    def draw(self):
        t = 1.0 - self.life / self.max_life          # 0 → 1
        k = self.kind
        if k == 'pop':
            size = self.kw.get('size', 60) * (0.4 + 0.9 * t)
            ui.draw_img(self.kw['img'], self.x, self.y, size, size, alpha=max(0.0, 1 - t))
        elif k == 'text':
            ui.text(self.kw['s'], self.x, self.y + 50 * t, self.kw.get('h', 40),
                    self.kw.get('color', 'yellow'), alpha=max(0.0, 1.0 - t * t))
        elif k == 'flash':
            ui.draw_img('px_white.png', config.W / 2, config.H / 2, config.W, config.H,
                        alpha=self.kw.get('a', 0.5) * (1 - t))
        elif k == 'banner':
            a = 1.0 if t < 0.7 else (1 - t) / 0.3
            ui.draw_img(self.kw['img'], config.W / 2, self.y, alpha=max(0.0, a))
        elif k in ('fallen', 'corpse'):
            cell, size = self.kw['cell'], self.kw['size']
            s = size * (1.0 - 0.6 * t)
            x = self.x + self.kw['vx'] * t
            y = self.y + self.kw['vy'] * t - 40 * t * t
            image = assets.image(self.kw['img'])
            image.opacify(max(0.0, 1 - t))
            image.clip_composite_draw(0, 0, cell, cell, self.kw['spin'] * t, '', x, y, s, s)
            image.opacify(1.0)


def _add(effect, important=False):
    if important or len(game_world.objects_in(4)) < LIMIT:
        game_world.add_object(effect, 4)


def pop(x, y, color='red', size=60):
    _add(Fx('pop', x, y, 0.35, img='fx_pop_%s.png' % color, size=size))


def float_text(x, y, s, color='yellow', h=40):
    _add(Fx('text', x, y, 0.9, s=s, color=color, h=h), True)


def damage_text(old, x, y, amount):
    """연속으로 받은 피해는 숫자 하나에 합쳐 보여 준다. (이펙트, 누적 피해)를 돌려준다."""
    if old and not old[0]._removed and old[0].max_life - old[0].life < 0.25:
        effect, total = old[0], old[1] + amount
        effect.kw['s'] = '−%d' % total
        effect.life = effect.max_life
        effect.x, effect.y = x, y
        return effect, total
    effect = Fx('text', x, y, 0.9, s='−%d' % amount, color='red', h=34)
    _add(effect, True)
    return effect, amount


def flash(a=0.5):
    _add(Fx('flash', 0, 0, 0.3, a=a), True)


def banner(img, y, life=1.8):
    _add(Fx('banner', 0, y, life, img=img), True)


def spark(x, y):
    """레이저가 닿는 지점의 불꽃 (가끔만 만든다)."""
    if random.random() < 0.15:
        pop(x + random.randint(-14, 14), y + random.randint(-10, 10), 'red', 60)


def fallen(x, y, sheet, spread=1.0, cell=40, size=28):
    """병사 사망 동작: 튕겨 나가 빙글 돌며 사라진다."""
    ang = random.uniform(0, math.tau)
    _add(Fx('fallen', x, y, 0.7, img=sheet, cell=cell, size=size,
            vx=math.cos(ang) * 45 * spread, vy=math.sin(ang) * 35 * spread + 20,
            spin=random.choice([-1, 1]) * random.uniform(3, 7)))


def corpse(x, y, img, cell, size):
    """적 사망 동작."""
    _add(Fx('corpse', x, y, 0.4, img=img, cell=cell, size=size,
            vx=random.uniform(-30, 30), vy=random.uniform(20, 50),
            spin=random.choice([-1, 1]) * random.uniform(3, 6)))
