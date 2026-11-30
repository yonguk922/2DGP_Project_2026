"""보급 상자: 총알로 부수면 병사가 한꺼번에 합류한다."""
import fx
import game_framework
import game_world
import sound
import ui

HITTABLE_Y = 780


class SupplyCrate:
    SIZE = 110

    def __init__(self, x, y, bonus, hp):
        self.x, self.y = x, y
        self.bonus = bonus
        self.hp = self.max_hp = hp
        self.bump = 0.0

    def update(self):
        dt = game_framework.frame_time
        self.y -= game_world.scroll_speed * dt
        self.bump = max(0.0, self.bump - dt)
        if self.y < -80:                       # 못 부수고 지나치면 기회를 놓친다
            game_world.remove_object(self)

    def draw(self):
        s = self.SIZE * (1.05 if self.bump > 0 else 1.0)
        ui.draw_img('crate.png', self.x, self.y, s, s)
        ratio = self.hp / self.max_hp
        ui.draw_img('px_black.png', self.x, self.y - 66, 100, 10, alpha=0.7)
        ui.draw_img('px_green.png', self.x - 48 + 48 * ratio, self.y - 66, max(1, 96 * ratio), 6)
        ui.text(str(max(0, self.hp)), self.x, self.y + 14, 38, 'white')
        ui.text('+%d' % self.bonus, self.x, self.y - 28, 30, 'yellow')

    def get_bb(self):
        r = self.SIZE * 0.5
        return self.x - r, self.y - r, self.x + r, self.y + r

    def open(self):
        game_world.remove_object(self)
        fx.pop(self.x, self.y, 'white', 200)
        sound.play('upgrade')
        sq = game_world.player
        if sq and sq.is_active():
            fx.float_text(sq.x, sq.y + sq.radius() + 40, '+%d' % self.bonus, 'yellow', 52)
            sq.set_count(sq.n + self.bonus)

    def hit(self, power):
        if self.hp <= 0 or self.y >= HITTABLE_Y:
            return
        self.hp -= power
        self.bump = 0.05
        if self.hp <= 0:
            self.hp = 0
            self.open()

    def handle_collision(self, group, other):
        if group == 'bullet:crate':
            self.hit(other.gate_power)
