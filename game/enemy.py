"""적 6종: 일반(Grunt) / 돌진형(Charger) / 원거리형(Shooter)
       / 방패병(Shield) / 폭탄병(Bomber) / 분열병(Splitter)

행동은 단순한 규칙 기반 AI: 거리 안에 들어오면 접근·추적, 사거리 안이면 사격.
"""
import math
import random

import assets
import camera
import config
import fx
import game_framework
import game_world
import sound
import ui
from bullet import spawn_enemy_bullet

APPROACH_Y = 620        # 이 높이 아래로 내려오면 병사 쪽으로 다가온다


def add_enemy(e):
    """적을 게임 월드와 충돌 그룹에 한 번에 등록."""
    game_world.add_object(e, 1)
    game_world.add_collision_pair('bullet:enemy', None, e)
    game_world.add_collision_pair('squad:enemy', None, e)
    return e


class Enemy:
    is_enemy = True
    IMG = 'enemy_grunt.png'
    CELL = 36
    SIZE = 32
    HP = 1
    DAMAGE = 1             # 부딪혔을 때 최소 피해
    RATIO = 0.0            # 부딪혔을 때 병사 수에 비례하는 피해
    COIN = 1
    FPS = 8
    HP_BAR = False

    def __init__(self, x, y, hp_scale=1.0):
        self.x, self.y = x, y
        self.hp = self.max_hp = self.HP * hp_scale
        self.frame = random.random() * 4
        self.image = assets.image(self.IMG)
        self.hit_t = 0.0

    def update(self):
        dt = game_framework.frame_time
        self.frame = (self.frame + self.FPS * dt) % 4
        self.hit_t = max(0.0, self.hit_t - dt)
        self.y -= game_world.scroll_speed * dt
        self.behave(dt)
        if self.y < -60:
            game_world.remove_object(self)

    def behave(self, dt):
        pass

    def keep_on_bridge(self):
        r = self.SIZE * 0.4
        self.x = max(config.BRIDGE_L + r, min(config.BRIDGE_R - r, self.x))

    def draw(self):
        s = self.SIZE * (1.15 if self.hit_t > 0 else 1.0)
        self.image.clip_draw(int(self.frame) * self.CELL, 0, self.CELL, self.CELL, self.x, self.y, s, s)
        if self.HP_BAR and self.hp < self.max_hp:
            w, ratio = self.SIZE, max(0.0, self.hp / self.max_hp)
            y = self.y + self.SIZE / 2 + 6
            ui.draw_img('px_black.png', self.x, y, w + 2, 7, alpha=0.7)
            ui.draw_img('px_red.png', self.x - w / 2 + w * ratio / 2, y, max(1, w * ratio), 5)

    def get_bb(self):
        r = self.SIZE * 0.42
        return self.x - r, self.y - r, self.x + r, self.y + r

    def hurt(self, damage):
        if self._removed:
            return
        self.hp -= damage
        self.hit_t = 0.08
        if self.hp <= 0.001:
            self.die()

    def die(self, reward=True):
        """사망: 회전하며 작아지는 연출을 남기고 제거."""
        if self._removed:
            return
        game_world.remove_object(self)
        fx.corpse(self.x, self.y, self.IMG, self.CELL, self.SIZE)
        fx.pop(self.x, self.y, 'red', self.SIZE * 2)
        sound.play('enemy_die')
        game_world.stats['kills'] += 1
        if reward:
            game_world.stats['coins'] += self.COIN

    def touch(self, squad):
        """병사와 부딪히면 함께 소멸 (일반 적은 1:1, 큰 적은 부대 규모에 비례한 피해)."""
        squad.take(max(self.DAMAGE, int(squad.n * self.RATIO)))
        self.die()

    def handle_collision(self, group, other):
        if group == 'bullet:enemy':
            self.hurt(other.damage)
        elif group == 'squad:enemy' and other.is_active():
            self.touch(other)


class Grunt(Enemy):
    """다리 위에 무리 지어 서 있다가, 가까워지면 정면으로 다가온다."""
    MARCH = 80
    RATIO = 0.004

    def __init__(self, x, y, hp_scale=1.0, march=None):
        super().__init__(x, y, hp_scale)
        self.march = self.MARCH if march is None else march
        self.always = march is not None

    def behave(self, dt):
        if self.always or self.y < APPROACH_Y or game_world.scroll_speed == 0:
            self.y -= self.march * dt


class Charger(Enemy):
    """병사 무리의 x 위치를 추적하며 빠르게 돌진."""
    IMG = 'enemy_charger.png'
    CELL = 56
    SIZE = 52
    HP = 3
    DAMAGE = 3
    RATIO = 0.015
    COIN = 3
    SIGHT = 720

    def behave(self, dt):
        sq = game_world.player
        if sq and self.y < self.SIGHT:
            dx = sq.x - self.x
            self.x += max(-150 * dt, min(150 * dt, dx))
            self.y -= 130 * dt
        self.keep_on_bridge()


class Shooter(Enemy):
    """다리 양옆에서 무리를 향해 탄을 발사."""
    IMG = 'enemy_shooter.png'
    CELL = 52
    SIZE = 48
    HP = 5
    DAMAGE = 1
    RATIO = 0.01
    COIN = 5
    FPS = 4
    HP_BAR = True

    def __init__(self, x, y, hp_scale=1.0):
        super().__init__(x, y, hp_scale)
        self.cool = 0.8

    def behave(self, dt):
        sq = game_world.player
        self.cool -= dt
        if sq and sq.is_active() and self.cool <= 0 and 250 < self.y < camera.view_h() - 40:
            dx, dy = sq.x - self.x, sq.y - self.y
            d = math.hypot(dx, dy) or 1
            sp = 270
            spawn_enemy_bullet(self.x, self.y - 20, dx / d * sp, dy / d * sp, max(1, int(sq.n * 0.01)))
            self.cool = 1.5


class Shield(Enemy):
    """방패병: 느리지만 매우 단단하다. 부딪히면 피해가 크므로 쏘면서 피해야 한다."""
    IMG = 'enemy_shield.png'
    CELL = 76
    SIZE = 74
    HP = 40
    DAMAGE = 8
    RATIO = 0.05
    COIN = 8
    FPS = 4
    HP_BAR = True

    def behave(self, dt):
        if self.y < APPROACH_Y:
            self.y -= 25 * dt


class Bomber(Enemy):
    """폭탄병: 다가와서 폭발한다. 멀리서 쏘아 터뜨리면 주변 적까지 휘말린다."""
    IMG = 'enemy_bomber.png'
    CELL = 46
    SIZE = 44
    HP = 4
    DAMAGE = 5
    COIN = 4
    FPS = 10
    BLAST = 100
    RATIO = 0.07

    def behave(self, dt):
        sq = game_world.player
        if sq and self.y < APPROACH_Y:
            dx = sq.x - self.x
            self.x += max(-60 * dt, min(60 * dt, dx))
            self.y -= 95 * dt
        self.keep_on_bridge()

    def die(self, reward=True):
        if self._removed:
            return
        super().die(reward)
        fx.pop(self.x, self.y, 'white', self.BLAST * 2)
        sound.play('explosion')
        for o in list(game_world.objects_in(1)):
            if getattr(o, 'is_enemy', False) and not o._removed:
                if math.hypot(o.x - self.x, o.y - self.y) <= self.BLAST:
                    o.hurt(12 * self.max_hp / self.HP)       # 적 체력 배율만큼 폭발도 강해진다


class Splitter(Enemy):
    """분열병: 쓰러지면 작은 적 3마리로 갈라진다."""
    IMG = 'enemy_splitter.png'
    CELL = 60
    SIZE = 58
    HP = 14
    DAMAGE = 5
    RATIO = 0.03
    COIN = 6
    FPS = 6
    HP_BAR = True

    def behave(self, dt):
        if self.y < APPROACH_Y:
            self.y -= 55 * dt

    def die(self, reward=True):
        if self._removed:
            return
        super().die(reward)
        if reward:
            for dx, dy in ((-34, 14), (0, 38), (34, 14)):
                g = Grunt(self.x + dx, self.y + dy, self.max_hp / self.HP * 0.5, march=100)
                g.keep_on_bridge()
                add_enemy(g)


KINDS = {'grunt': Grunt, 'charger': Charger, 'shooter': Shooter,
         'shield': Shield, 'bomber': Bomber, 'splitter': Splitter}
