"""병사 무리 (Squad): 수·대형·이동·자동 사격 + 상태 머신(RUN / FIGHT / WIN / DEAD)."""
import math
import random

import assets
import config
import fx
import game_framework
import game_world
import save_data
import sound
import ui
import weapons
from bullet import Bullet
from soldier import Soldier
from state_machine import StateMachine, event_is

SHOW_MAX = 100          # 화면에는 최대 100명까지만 그린다
SPACING = 11.0          # 병사 간격 (해바라기 나선 배치)
MOVE_SPEED = 430.0
DRAG_SPEED = 1000.0
MAX_FALLEN = 10         # 한 번에 보여 주는 쓰러지는 병사 수

# 나선(황금각) 배치 좌표를 미리 계산 → 병사 수가 늘면 원이 커진다
OFFSETS = []
for _i in range(SHOW_MAX):
    _r = SPACING * math.sqrt(_i + 0.5)
    _a = _i * 2.399963
    OFFSETS.append((_r * math.cos(_a), _r * math.sin(_a) * 0.9))


# ---------------------------------------------------------------- 상태
class Run:
    @staticmethod
    def enter(sq, e):
        sq.anim_fps = 10

    @staticmethod
    def exit(sq, e):
        pass

    @staticmethod
    def do(sq):
        sq.animate()
        sq.fire()

    @staticmethod
    def draw(sq):
        sq.draw_soldiers()


class Fight:
    """보스전: 다리 스크롤은 멈추고 제자리에서 사격."""

    @staticmethod
    def enter(sq, e):
        sq.anim_fps = 5

    @staticmethod
    def exit(sq, e):
        pass

    @staticmethod
    def do(sq):
        sq.animate()
        sq.fire()

    @staticmethod
    def draw(sq):
        sq.draw_soldiers()


class Win:
    DURATION = 2.0

    @staticmethod
    def enter(sq, e):
        sq.anim_fps = 12
        sq.state_t = 0.0

    @staticmethod
    def exit(sq, e):
        pass

    @staticmethod
    def do(sq):
        sq.state_t += game_framework.frame_time
        sq.animate()

    @staticmethod
    def draw(sq):
        sq.draw_soldiers(bounce=sq.state_t * 9)


class Dead:
    """소멸 연출: 병사들이 사방으로 쓰러지며 사라진다."""
    DURATION = 1.2

    @staticmethod
    def enter(sq, e):
        sq.state_t = 0.0
        fx.pop(sq.x, sq.y, 'red', 200)
        for s in sq.soldiers[:30]:
            fx.fallen(sq.x + s.ox, sq.y + s.oy, sq.weapon_sheet(), spread=2.5)
        sq.soldiers = []

    @staticmethod
    def exit(sq, e):
        pass

    @staticmethod
    def do(sq):
        sq.state_t += game_framework.frame_time

    @staticmethod
    def draw(sq):
        pass


class Squad:
    def __init__(self, n, weapon=weapons.PISTOL):
        self.n = max(1, min(n, config.MAX_SOLDIERS))
        self.peak = self.n           # 이번 판의 최대 병사 수 (최고 기록용)
        self.weapon = weapon
        self.x = config.W / 2
        self.y = config.SQUAD_Y
        self.dir = 0                 # 키보드 이동 방향 (-1, 0, 1)
        self.target_x = None         # 마우스 드래그 목표
        self.anim_fps = 10
        self.fire_t = 0.0
        self.state_t = 0.0
        self.hurt_t = 0.0
        self.hurt_text = None        # 떠 있는 피해 숫자
        self.fire_rate = save_data.fire_rate()          # 업그레이드: 발사 속도
        self.damage_mult = save_data.damage_mult()      # 업그레이드: 공격력
        self.soldiers = [Soldier(*OFFSETS[i], spawn=False) for i in range(self.shown())]
        self.pill = assets.image('pill.png')
        self.sm = StateMachine(self)
        self.sm.start(Run)
        self.sm.set_transitions({
            Run: {event_is('BOSS_ARRIVED'): Fight, event_is('ALL_DEAD'): Dead},
            Fight: {event_is('BOSS_DEAD'): Win, event_is('ALL_DEAD'): Dead},
            Win: {},
            Dead: {},
        })

    # ---- 크기 / 판정
    def shown(self):
        return min(self.n, SHOW_MAX)

    def radius(self):
        return SPACING * math.sqrt(max(1, self.shown())) + 12

    def get_bb(self):
        r = self.radius() * 0.85
        return self.x - r, self.y - r, self.x + r, self.y + r

    def is_active(self):
        return self.sm.cur_state in (Run, Fight) and self.n > 0

    def is_dead(self):
        return self.sm.cur_state is Dead

    def dead_finished(self):
        return self.sm.cur_state is Dead and self.state_t >= Dead.DURATION

    def win_finished(self):
        return self.sm.cur_state is Win and self.state_t >= Win.DURATION

    # ---- 병사 수 변경
    def set_count(self, n):
        """게이트 통과 등으로 병사 수를 바꾼다. 0 이하가 되면 전멸."""
        n = max(0, min(n, config.MAX_SOLDIERS))
        self.n = n
        self.peak = max(self.peak, n)
        if n <= 0:
            self.kill()
        else:
            self.sync()

    def sync(self):
        """화면에 보이는 병사 객체 수를 실제 병사 수에 맞춘다."""
        want = self.shown()
        have = len(self.soldiers)
        if want > have:
            self.soldiers += [Soldier(*OFFSETS[i]) for i in range(have, want)]
        elif want < have:
            for s in self.soldiers[want:][-MAX_FALLEN:]:
                fx.fallen(self.x + s.ox, self.y + s.oy, self.weapon_sheet())
            del self.soldiers[want:]

    def take(self, k):
        """적·보스의 공격으로 병사 k명 감소."""
        if not self.is_active() or k <= 0:
            return
        k = min(k, self.n)
        fx.pop(self.x, self.y + self.radius() * 0.5, 'blue', 70)
        self.hurt_text = fx.damage_text(self.hurt_text, self.x, self.y + self.radius() + 20, k)
        sound.play('soldier_lost')
        self.hurt_t = 0.15
        before = len(self.soldiers)
        self.set_count(self.n - k)
        if self.n > 0 and before == len(self.soldiers):  # 100명 넘게 남아 있어도 쓰러지는 모습은 보여 준다
            for s in random.sample(self.soldiers, min(k, 5)):
                fx.fallen(self.x + s.ox, self.y + s.oy, self.weapon_sheet())

    def kill(self):
        self.n = 0
        if self.sm.cur_state in (Run, Fight):
            sound.play('soldier_lost')
            self.sm.handle_event(('ALL_DEAD', 0))      # 즉시 전이 (같은 프레임에 게임오버 연출 시작)

    # ---- 무기
    def weapon_sheet(self):
        return weapons.WEAPONS[self.weapon]['sheet']

    def upgrade_weapon(self, tier):
        if tier <= self.weapon or not self.is_active():
            return False
        self.weapon = tier
        self.fire_t = 0.0
        sound.play('weapon_up')
        fx.pop(self.x, self.y, 'white', 240)
        fx.banner('t_get_mg.png' if tier == weapons.MACHINE_GUN else 't_get_cannon.png', 330, 1.6)
        return True

    # ---- 갱신
    def update(self):
        dt = game_framework.frame_time
        self.hurt_t = max(0.0, self.hurt_t - dt)
        if self.sm.cur_state in (Run, Fight):
            self.move(dt)
        self.sm.update()

    def move(self, dt):
        if self.target_x is not None:                      # 마우스 드래그
            dx = self.target_x - self.x
            self.x += max(-DRAG_SPEED * dt, min(DRAG_SPEED * dt, dx))
        else:
            self.x += self.dir * MOVE_SPEED * dt
        # 다리 밖으로는 못 나감
        r = min(self.radius(), 120)
        self.x = max(config.BRIDGE_L + r * 0.75, min(config.BRIDGE_R - r * 0.75, self.x))

    def animate(self):
        dt = game_framework.frame_time
        for s in self.soldiers:
            s.update(dt, self.anim_fps)

    def fire(self):
        """병사 수에 비례해 앞쪽으로 탄 발사 (발사 수 상한을 넘는 화력은 탄 위력으로)."""
        self.fire_t -= game_framework.frame_time
        if self.fire_t > 0 or self.n <= 0:
            return
        w = weapons.WEAPONS[self.weapon]
        self.fire_t = w['interval'] / self.fire_rate
        shots, power = weapons.volley(self.weapon, self.n)
        damage = w['damage'] * power * self.damage_mult
        shooters = random.sample(self.soldiers, min(shots, len(self.soldiers)))
        for s in shooters:
            s.shoot()
            b = Bullet(self.x + s.ox, self.y + s.oy + 14, damage, self.weapon)
            game_world.add_object(b, 2)
            for group in ('bullet:enemy', 'bullet:gate', 'bullet:crate', 'bullet:boss'):
                game_world.add_collision_pair(group, b, None)
        sound.play(w['sound'])

    # ---- 그리기
    def draw_soldiers(self, bounce=0.0):
        image = assets.image(self.weapon_sheet())
        flash = self.hurt_t > 0
        if flash:
            image.opacify(0.55)
        for s in sorted(self.soldiers, key=lambda s: -s.oy):      # 뒤(위)쪽 병사부터
            s.draw(image, self.x, self.y, bounce)
        if flash:
            image.opacify(1.0)

    def draw(self):
        self.sm.draw()
        if self.sm.cur_state is not Dead:
            ly = max(24, self.y - self.radius() - 14)
            self.pill.draw(self.x, ly, 96, 34)
            ui.text(str(self.n), self.x, ly, 26, 'white')

    def handle_collision(self, group, other):
        if group == 'squad:ebullet':
            self.take(other.damage)
