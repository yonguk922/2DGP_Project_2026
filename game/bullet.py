"""병사의 탄(권총탄·기관총탄·전차포탄) / 적의 탄."""
import math

import assets
import config
import fx
import game_framework
import game_world
import sound
import weapons


class Bullet:
    """병사가 쏘는 탄. 위로 날아가며 적·게이트·상자·보스에 맞으면 사라진다."""

    def __init__(self, x, y, damage=1.0, tier=weapons.PISTOL):
        w = weapons.WEAPONS[tier]
        self.x, self.y = x, y
        self.vy = w['speed']
        self.damage = damage
        self.gate_power = w['gate_power']
        self.splash = w['splash']
        self.image = assets.image(w['bullet'])

    def update(self):
        self.y += self.vy * game_framework.frame_time
        if self.y > config.H + 20:
            game_world.remove_object(self)

    def draw(self):
        self.image.draw(self.x, self.y)

    def get_bb(self):
        r = 8 if self.splash else 5
        return self.x - r, self.y - r, self.x + r, self.y + r + 3

    def explode(self, direct_hit):
        """전차포: 맞은 지점 주변의 다른 적에게도 피해."""
        fx.pop(self.x, self.y, 'white', self.splash * 1.4)
        sound.play('explosion')
        for o in list(game_world.objects_in(1)):
            if o is direct_hit or not getattr(o, 'is_enemy', False) or o._removed:
                continue
            if math.hypot(o.x - self.x, o.y - self.y) <= self.splash:
                o.hurt(self.damage * weapons.SPLASH_RATIO)

    def handle_collision(self, group, other):
        if group in ('bullet:enemy', 'bullet:gate', 'bullet:crate', 'bullet:boss'):
            game_world.remove_object(self)
            if self.splash:
                self.explode(other)


class EnemyBullet:
    """원거리형 적·보스가 쏘는 탄. 병사에 맞으면 병사 감소."""

    def __init__(self, x, y, vx, vy, damage=1):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.damage = damage
        self.image = assets.image('bullet_enemy.png')

    def update(self):
        dt = game_framework.frame_time
        self.x += self.vx * dt
        self.y += (self.vy - game_world.scroll_speed) * dt
        if self.y < -30 or self.y > config.H + 80 or self.x < -30 or self.x > config.W + 30:
            game_world.remove_object(self)

    def draw(self):
        self.image.draw(self.x, self.y, 20, 20)

    def get_bb(self):
        return self.x - 7, self.y - 7, self.x + 7, self.y + 7

    def handle_collision(self, group, other):
        if group == 'squad:ebullet':
            game_world.remove_object(self)


def spawn_enemy_bullet(x, y, vx, vy, damage=1):
    """적 탄을 월드와 충돌 그룹에 한 번에 등록."""
    b = EnemyBullet(x, y, vx, vy, damage)
    game_world.add_object(b, 2)
    game_world.add_collision_pair('squad:ebullet', None, b)
    return b
