"""숫자 게이트. 두 개 1조로 나오며, 총알을 맞히면 값이 바뀐다 (상한 없음)."""
import game_framework
import game_world
import fx
import sound
import ui

FLIP_HITS = 40       # ÷ 게이트는 이만큼 맞히면 × 게이트로 뒤집힌다
TRIPLE_HITS = 200    # ×2 게이트를 (뒤집힌 것 포함) 이만큼 더 맞히면 ×3 이 된다
HITTABLE_Y = 780     # 화면 위쪽에 막 나타난 게이트는 아직 맞지 않는다
COUNT_SPEED = 14.0   # 표시 숫자가 실제 값을 따라가는 빠르기


class Gate:
    W, H = 400, 110              # 두 개가 다리 폭을 빈틈없이 나눠 가진다

    def __init__(self, x, y, op, value):
        self.x, self.y = x, y
        self.op = op              # 'add'(부호 있는 값) / 'mul' / 'div'
        self.value = value
        self.shown = float(value)         # 화면에 보여 주는 값 (부드럽게 올라간다)
        self.heat = 0.0                   # 맞고 있는 정도 (숫자가 살짝 커진다)
        self.hits = 0             # 지금 단계(÷2 또는 ×2)에서 맞은 횟수
        self.used = False
        self.partner = None
        self.fade = 1.0
        self.flip_t = 0.0

    # ---- 값 / 표시
    def display_value(self):
        return int(round(self.shown)) if self.op == 'add' else self.value

    def is_good(self):
        if self.op == 'add':
            return self.display_value() >= 0
        return self.op == 'mul'

    def label(self):
        if self.op == 'add':
            v = self.display_value()
            return ('+%d' if v >= 0 else '−%d') % abs(v)
        return ('×%d' if self.op == 'mul' else '÷%d') % self.value

    def apply(self, n):
        if self.op == 'add':
            return max(0, n + self.value)
        if self.op == 'mul':
            return n * self.value
        return n // self.value          # 연산 결과는 정수로 내림

    # ---- 게임 루프
    def update(self):
        dt = game_framework.frame_time
        self.y -= game_world.scroll_speed * dt
        self.heat = max(0.0, self.heat - dt * 4)
        self.flip_t = max(0.0, self.flip_t - dt)
        gap = self.value - self.shown
        if gap:
            step = max(abs(gap) * COUNT_SPEED, 20.0) * dt     # 차이가 클수록 빠르게
            self.shown = self.value if step >= abs(gap) else self.shown + (step if gap > 0 else -step)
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
        if sq and sq.is_active() and abs(self.y - sq.y) < self.H / 2 and abs(sq.x - self.x) <= self.W / 2:
            self.pass_through(sq)

    def pass_through(self, sq):
        before = sq.n
        after = self.apply(before)
        good = after >= before
        self.shown = float(self.value)
        fx.float_text(sq.x, sq.y + sq.radius() + 40, self.label(), 'yellow' if good else 'red', 52)
        fx.pop(sq.x, sq.y, 'blue' if good else 'red', 180)
        sound.play('gate_up' if good else 'gate_down')
        self.disable()
        if self.partner:
            self.partner.disable()
        sq.set_count(after)

    def disable(self):
        self.used = True
        game_world.remove_collision_object(self)

    def hit(self, power):
        """총알·레이저에 맞았을 때."""
        if self.used or self.y >= HITTABLE_Y:
            return
        if self.op == 'add':
            self.value += power                       # −15 → −14 → … → 0 → +100 … (상한 없음)
            self.heat = min(1.0, self.heat + 0.25)
            return
        goal = self.charge_goal()
        if goal is None:                              # ×3 은 더 오르지 않는다
            return
        self.heat = min(1.0, self.heat + 0.25)
        self.hits += power
        if self.hits >= goal:
            if self.op == 'div':
                self.op = 'mul'                       # ÷2 → ×2
            else:
                self.value = 3                        # ×2 → ×3
            self.hits = 0
            self.flip_t = 0.25
            sound.play('gate_flip')
            fx.pop(self.x, self.y, 'white', 200)

    def charge_goal(self):
        """다음 단계로 바뀌기까지 맞혀야 하는 횟수. 더 바뀌지 않으면 None."""
        if self.op == 'div':
            return FLIP_HITS
        if self.op == 'mul' and self.value == 2:
            return TRIPLE_HITS
        return None

    def draw(self):
        a = max(0.0, self.fade)
        good = self.is_good()
        k = 1.0 + self.flip_t * 0.4
        if self.op == 'mul' and self.value >= 3:
            image, color = 'gate_gold.png', 'navy'
        else:
            image, color = ('gate_blue.png', 'white') if good else ('gate_red.png', 'navy')
        ui.draw_img(image, self.x, self.y, 392 * k, self.H * k, alpha=a)
        ui.text(self.label(), self.x, self.y - 4, int(60 + 10 * self.heat), color, alpha=a)
        goal = self.charge_goal()
        if goal and not self.used:                    # 다음 단계까지 진행도 표시
            ratio = min(1.0, self.hits / goal)
            bar = 'px_green.png' if self.op == 'div' else 'px_yellow.png'
            ui.draw_img('px_black.png', self.x, self.y - 44, 220, 8, alpha=0.5)
            ui.draw_img(bar, self.x - 110 + 110 * ratio, self.y - 44, 220 * ratio + 0.01, 8)

    def get_bb(self):
        return self.x - self.W / 2 + 2, self.y - self.H / 2, self.x + self.W / 2 - 2, self.y + self.H / 2

    def handle_collision(self, group, other):
        if group == 'bullet:gate':
            self.hit(other.gate_power)
