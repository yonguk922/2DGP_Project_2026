"""숫자 게이트. 두 개 1조로 나오며, 총알을 맞히면 값이 바뀐다."""
import config
import game_framework
import game_world
import fx
import sound
import ui

FLIP_HITS = 30       # ÷ 게이트는 이 횟수만큼 맞히면 × 게이트로 뒤집힌다
MAX_BONUS = 15       # +/− 게이트는 총알로 최대 +15까지만 올라간다 (병사가 많을 때 무한 증가 방지)
HITTABLE_Y = 780     # 화면 위쪽에 막 나타난 게이트는 아직 맞지 않는다


class Gate:
    W, H = 170, 110

    def __init__(self, x, y, op, value):
        self.x, self.y = x, y
        self.op = op              # 'add'(부호 있는 값) / 'mul' / 'div'
        self.value = value
        self.hits = 0
        self.used = False
        self.partner = None
        self.fade = 1.0
        self.bump = 0.0

    # ---- 값 / 표시
    def is_good(self):
        if self.op == 'add':
            return self.value >= 0
        return self.op == 'mul'

    def label(self):
        if self.op == 'add':
            return ('+%d' if self.value >= 0 else '−%d') % abs(self.value)
        return ('×%d' if self.op == 'mul' else '÷%d') % self.value

    def apply(self, n):
        if self.op == 'add':
            result = n + self.value
        elif self.op == 'mul':
            result = n * self.value
        else:
            result = n // self.value          # 연산 결과는 정수로 내림
        return max(0, min(result, config.MAX_SOLDIERS))

    # ---- 게임 루프
    def update(self):
        dt = game_framework.frame_time
        self.y -= game_world.scroll_speed * dt
        self.bump = max(0.0, self.bump - dt)
        if self.used:
            self.fade -= dt * 4
            if self.fade <= 0:
                game_world.remove_object(self)
            return
        if self.y < -80:
            game_world.remove_object(self)
            return
        sq = game_world.player
        # 통과 판정: 무리의 중심이 게이트 안에 들어오면 한 번만 연산 적용
        if sq and sq.is_active() and abs(self.y - sq.y) < self.H / 2 and abs(sq.x - self.x) < self.W / 2:
            self.pass_through(sq)

    def pass_through(self, sq):
        before = sq.n
        after = self.apply(before)
        good = after >= before
        fx.float_text(sq.x, sq.y + 90, self.label(), 'yellow' if good else 'red', 44)
        fx.pop(sq.x, sq.y, 'blue' if good else 'red', 160)
        sound.play('gate_up' if good else 'gate_down')
        self.disable()
        if self.partner:
            self.partner.disable()
        sq.set_count(after)

    def disable(self):
        self.used = True
        game_world.remove_collision_object(self)

    def draw(self):
        a = max(0.0, self.fade)
        img = 'gate_blue.png' if self.is_good() else 'gate_red.png'
        k = 1.0 + self.bump * 0.6
        ui.draw_img(img, self.x, self.y, self.W * k, self.H * k, alpha=a)
        color = 'white' if self.is_good() else 'navy'
        ui.text(self.label(), self.x, self.y - 6, 54, color, alpha=a)
        if self.op == 'div' and not self.used:           # 뒤집히기까지 진행도 표시
            ratio = min(1.0, self.hits / FLIP_HITS)
            ui.draw_img('px_black.png', self.x, self.y - 44, 120, 6, alpha=0.5)
            ui.draw_img('px_green.png', self.x - 60 + 60 * ratio, self.y - 44, 120 * ratio + 0.01, 6)

    def get_bb(self):
        return self.x - self.W / 2, self.y - self.H / 2, self.x + self.W / 2, self.y + self.H / 2

    def handle_collision(self, group, other):
        if group == 'bullet:gate' and not self.used and self.y < HITTABLE_Y:
            before = self.hits
            self.hits += other.gate_power
            if self.op == 'add':
                gain = min(self.hits, MAX_BONUS) - min(before, MAX_BONUS)
                if gain > 0:
                    self.value += gain                    # −15 → −14 → … → +5
                    self.bump = 0.06
            elif self.op == 'div' and self.hits >= FLIP_HITS:
                self.op = 'mul'                       # ÷2 → ×2
                self.bump = 0.15
                sound.play('gate_flip')
                fx.pop(self.x, self.y, 'white', 140)
