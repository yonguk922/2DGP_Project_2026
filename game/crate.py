"""무기 상자: 총알로 부수면 병사들의 무기가 진화한다 (권총 → 기관총 → 전차포)."""
import fx
import game_framework
import game_world
import sound
import ui
import weapons

HITTABLE_Y = 780


class WeaponCrate:
    SIZE = 96

    def __init__(self, x, y, tier, hp):
        self.x, self.y = x, y
        self.tier = tier
        self.hp = self.max_hp = hp
        self.bump = 0.0

    def update(self):
        dt = game_framework.frame_time
        self.y -= game_world.scroll_speed * dt
        self.bump = max(0.0, self.bump - dt)
        if self.y < -80:                       # 못 부수고 지나치면 기회를 놓친다
            game_world.remove_object(self)

    def draw(self):
        s = self.SIZE * (1.08 if self.bump > 0 else 1.0)
        img = 'crate_mg.png' if self.tier == weapons.MACHINE_GUN else 'crate_cannon.png'
        ui.draw_img(img, self.x, self.y, s, s)
        ratio = self.hp / self.max_hp
        ui.draw_img('px_black.png', self.x, self.y - 58, 84, 10, alpha=0.7)
        ui.draw_img('px_green.png', self.x - 40 + 40 * ratio, self.y - 58, max(1, 80 * ratio), 6)
        ui.text(str(max(0, self.hp)), self.x, self.y - 22, 36, 'white')

    def get_bb(self):
        r = self.SIZE * 0.5
        return self.x - r, self.y - r, self.x + r, self.y + r

    def open(self):
        game_world.remove_object(self)
        fx.pop(self.x, self.y, 'white', 180)
        sq = game_world.player
        if not sq or not sq.upgrade_weapon(self.tier):
            bonus = 20                          # 이미 더 좋은 무기라면 코인으로 보상
            game_world.stats['coins'] += bonus
            fx.float_text(self.x, self.y + 40, '+%d' % bonus, 'yellow', 36)
            sound.play('upgrade')

    def handle_collision(self, group, other):
        if group == 'bullet:crate' and self.hp > 0 and self.y < HITTABLE_Y:
            self.hp -= other.gate_power
            self.bump = 0.05
            if self.hp <= 0:
                self.hp = 0
                self.open()
