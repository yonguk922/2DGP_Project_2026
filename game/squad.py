"""병사 무리 (Squad): 수·합체·대형·이동·자동 사격 + 상태 머신(RUN / FIGHT / WIN / DEAD)."""
import math
import random

import assets
import camera
import config
import fx
import game_framework
import game_world
import save_data
import sound
import ui
import units
from bullet import Bullet
from soldier import Soldier
from state_machine import StateMachine, event_is
from units import NORMAL, MG, ROBOT

MOVE_SPEED = 560.0
DRAG_SPEED = 1500.0
HIT_RATIO = 0.65        # 판정 크기 = 부대 반지름 × 이 비율 (가장자리를 스치는 탄은 피한 것으로)
HIT_MAX = 62            # 부대가 아무리 커져도 판정은 이보다 커지지 않는다 (탄을 피할 수 있게)
MAX_FALLEN = 10         # 한 번에 보여 주는 쓰러지는 병사 수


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
        sq.draw_lasers()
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
        sq.draw_lasers()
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
        fx.pop(sq.x, sq.y, 'red', 220)
        for s in sq.all_soldiers()[:30]:
            sq.fall(s, spread=2.5)
        sq.soldiers = {ROBOT: [], MG: [], NORMAL: []}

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
    def __init__(self, n):
        self.n = max(1, int(n))
        self.peak = self.n           # 이번 판의 최대 병사 수 (최고 기록용)
        self.x = config.CENTER_X
        self.y = config.SQUAD_Y
        self.dir = 0                 # 키보드 이동 방향 (-1, 0, 1)
        self.target_x = None         # 마우스 드래그 목표
        self.anim_fps = 10
        self.fire_t = {NORMAL: 0.0, MG: 0.0}
        self.laser_t = 0.0           # 레이저 주기
        self.tick_t = 0.0
        self.state_t = 0.0
        self.hurt_t = 0.0
        self.hurt_text = None        # 떠 있는 피해 숫자
        self.fire_rate = save_data.fire_rate()          # 업그레이드: 발사 속도
        self.damage_mult = save_data.damage_mult()      # 업그레이드: 공격력
        self.soldiers = {ROBOT: [], MG: [], NORMAL: []}
        self._radius = 20.0
        self.met = set()             # 합체 안내를 이미 보여 준 종류
        self.sync(spawn=False)
        self.pill = assets.image('pill.png')
        self.sm = StateMachine(self)
        self.sm.start(Run)
        self.sm.set_transitions({
            Run: {event_is('BOSS_ARRIVED'): Fight, event_is('ALL_DEAD'): Dead},
            Fight: {event_is('BOSS_DEAD'): Win, event_is('ALL_DEAD'): Dead},
            Win: {},
            Dead: {},
        })

    # ---- 구성 / 크기 / 판정
    def counts(self):
        return units.decompose(self.n)

    def all_soldiers(self):
        return self.soldiers[ROBOT] + self.soldiers[MG] + self.soldiers[NORMAL]

    def radius(self):
        return self._radius

    def hit_radius(self):
        return min(self._radius * HIT_RATIO, HIT_MAX)

    def get_bb(self):
        r = self.hit_radius()
        return self.x - r, self.y - r, self.x + r, self.y + r

    def is_active(self):
        return self.sm.cur_state in (Run, Fight) and self.n > 0

    def is_dead(self):
        return self.sm.cur_state is Dead

    def dead_finished(self):
        return self.sm.cur_state is Dead and self.state_t >= Dead.DURATION

    def win_finished(self):
        return self.sm.cur_state is Win and self.state_t >= Win.DURATION

    # ---- 병사 수 변경 / 합체
    def set_count(self, n):
        """게이트 통과 등으로 병사 수를 바꾼다(상한 없음). 0 이하가 되면 전멸."""
        n = max(0, int(n))
        grew = n > self.n
        before = self.counts()
        self.n = n
        self.peak = max(self.peak, n)
        if n <= 0:
            self.kill()
            return
        self.sync(losing=not grew)
        if grew:
            self.announce_merge(before, self.counts())

    def announce_merge(self, before, after):
        for kind, image in ((ROBOT, 't_merge_robot.png'), (MG, 't_merge_mg.png')):
            if after[kind] > before[kind]:
                sound.play('weapon_up')
                fx.pop(self.x, self.y, 'white', 260 if kind == ROBOT else 160)
                if kind not in self.met or kind == ROBOT:
                    self.met.add(kind)
                    fx.banner(image, 330, 1.5)
                break

    def sync(self, spawn=True, losing=False):
        """화면의 병사 객체를 실제 구성에 맞추고 대형을 다시 잡는다.
        losing=True 면 빠지는 병사의 쓰러지는 모습을 보여 준다(합체로 빠질 때는 보여 주지 않음)."""
        shown = self.counts()
        shown[ROBOT] = min(shown[ROBOT], units.ROBOT_SHOW_MAX)
        slots, self._radius = units.formation(shown)
        fallen = 0
        for kind, group in self.soldiers.items():
            want = shown[kind]
            if losing:
                for s in group[want:]:
                    if fallen < MAX_FALLEN:
                        self.fall(s)
                        fallen += 1
            del group[want:]
            for i, (sx, sy) in enumerate(slots[kind]):
                if i < len(group):
                    group[i].slot_x, group[i].slot_y = sx, sy
                else:
                    group.append(Soldier(kind, sx, sy, spawn))

    def fall(self, soldier, spread=1.0):
        info = units.UNITS[soldier.kind]
        fx.fallen(self.x + soldier.ox, self.y + soldier.oy, info['sheet'], spread, info['cell'], info['size'])

    def take(self, k):
        """적·보스의 공격으로 병사 k명 감소. (로봇·기관총병은 깎인 만큼 아래 단계로 나뉜다)"""
        if not self.is_active() or k <= 0:
            return
        k = min(int(k), self.n)
        fx.pop(self.x, self.y + self.radius() * 0.5, 'blue', 70)
        self.hurt_text = fx.damage_text(self.hurt_text, self.x, self.y + self.radius() + 20, k)
        sound.play('soldier_lost')
        self.hurt_t = 0.15
        self.set_count(self.n - k)

    def kill(self):
        self.n = 0
        if self.sm.cur_state in (Run, Fight):
            sound.play('soldier_lost')
            self.sm.handle_event(('ALL_DEAD', 0))      # 즉시 전이 (같은 프레임에 게임오버 연출 시작)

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
        r = min(self.radius() * 0.75, 110)
        self.x = max(config.BRIDGE_L + r, min(config.BRIDGE_R - r, self.x))

    def animate(self):
        dt = game_framework.frame_time
        for s in self.all_soldiers():
            s.update(dt, self.anim_fps)

    # ---- 공격
    def fire(self):
        self.fire_guns(NORMAL)
        self.fire_guns(MG)
        self.fire_lasers()

    def fire_guns(self, kind):
        """일반 병사·기관총병: 앞쪽으로 탄 발사."""
        self.fire_t[kind] -= game_framework.frame_time
        group = self.soldiers[kind]
        if self.fire_t[kind] > 0 or not group:
            return
        info = units.UNITS[kind]
        self.fire_t[kind] = info['interval'] / self.fire_rate
        shots, damage = units.volley(kind, len(group))
        for s in random.sample(group, min(shots, len(group))):
            s.shoot()
            b = Bullet(self.x + s.ox, self.y + s.oy + 14, damage * self.damage_mult, kind)
            game_world.add_object(b, 2)
            for target in ('bullet:enemy', 'bullet:gate', 'bullet:crate', 'bullet:boss'):
                game_world.add_collision_pair(target, b, None)
        sound.play(info['sound'])

    def laser_on(self):
        return bool(self.soldiers[ROBOT]) and self.laser_t < units.LASER_ON

    def beams(self):
        """켜진 레이저들의 (x, 시작 y)."""
        return [(self.x + s.ox, self.y + s.oy + 36) for s in self.soldiers[ROBOT]]

    def fire_lasers(self):
        """로봇: 주기적으로 관통 레이저를 발사해 앞의 모든 것에 피해를 준다."""
        robots = self.soldiers[ROBOT]
        if not robots:
            self.laser_t = 0.0
            return
        dt = game_framework.frame_time
        self.laser_t = (self.laser_t + dt) % (units.LASER_ON + units.LASER_OFF)
        if not self.laser_on():
            self.tick_t = 0.0
            return
        for s in robots:
            s.shoot()
        self.tick_t -= dt
        if self.tick_t > 0:
            return
        self.tick_t += units.LASER_TICK
        sound.play('laser')
        # 화면에 그리지 못한 로봇의 화력은 그려진 레이저에 나눠 싣는다
        share = self.counts()[ROBOT] / len(robots)
        cycle = (units.LASER_ON + units.LASER_OFF) / units.LASER_ON
        damage = units.ROBOT_DPS * units.LASER_TICK * cycle * share * self.damage_mult * self.fire_rate
        for bx, by in self.beams():
            self.apply_beam(bx, by, damage)

    def apply_beam(self, bx, by, damage):
        half = units.LASER_WIDTH / 2
        for o in list(game_world.objects_in(1)):
            if o._removed:
                continue
            left, bottom, right, top = o.get_bb()
            if right < bx - half or left > bx + half or top < by or bottom > camera.view_h() - 20:
                continue
            if getattr(o, 'is_enemy', False):
                o.hurt(damage)
            elif left <= bx <= right:            # 게이트·상자: 빔의 중심이 닿아야 한다
                o.hit(units.LASER_GATE_POWER)
        boss = game_world.boss
        if boss:
            left, _, right, _ = boss.get_bb()
            if left - half <= bx <= right + half:
                boss.damage(damage)

    # ---- 그리기
    def draw_lasers(self):
        if not self.laser_on():
            return
        boss = game_world.boss
        flicker = 1.0 + 0.18 * math.sin(self.laser_t * 70)
        for bx, by in self.beams():
            top = camera.view_h()
            if boss and boss.arrived():
                left, bottom, right, _ = boss.get_bb()
                if left <= bx <= right:
                    top = bottom + 30
                    fx.spark(bx, top)
            ui.draw_img('laser.png', bx, (by + top) / 2, units.LASER_WIDTH * flicker, top - by, alpha=0.9)

    def draw_soldiers(self, bounce=0.0):
        flash = self.hurt_t > 0
        # 뒤(위)쪽부터, 로봇은 병사들에 가려지지 않게 맨 위에 그린다
        group = sorted(self.all_soldiers(), key=lambda s: (s.kind == ROBOT, -s.oy))
        images = {k: assets.image(u['sheet']) for k, u in units.UNITS.items()}
        if flash:
            for image in images.values():
                image.opacify(0.55)
        for s in group:
            s.draw(images[s.kind], self.x, self.y, bounce)
        if flash:
            for image in images.values():
                image.opacify(1.0)

    def draw(self):
        self.sm.draw()
        if self.sm.cur_state is not Dead:
            ly = max(22, self.y - self.radius() - 12)
            width = max(96, 20 * len(str(self.n)) + 44)
            self.pill.draw(self.x, ly, width, 34)
            ui.text(str(self.n), self.x, ly, 26, 'white')

    def handle_collision(self, group, other):
        if group == 'squad:ebullet':
            self.take(other.damage)
