"""보스: HP 바 + 패턴 상태 머신 (ENTER → IDLE → WARN → ATTACK → COOLDOWN → … → DEAD).

패턴  slam   : 바닥에 경고 표시 → 범위 안 병사 감소
      fan    : 부채꼴 탄막
      summon : 졸개 소환
      hell   : (2페이즈) 지옥불 — 안전한 칸 하나를 빼고 모두 불탄다
      wall   : (2페이즈) 탄막 벽 — 줄마다 있는 틈을 따라 피한다

2페이즈(최종 보스): HP 를 모두 깎으면 SHIFT 상태 — 화면이 뒤틀리며 줄어들어 다리가 길어지고,
보스는 더 많은 HP 를 채우며 새 패턴으로 공격한다.
"""
import math
import random

import assets
import camera
import config
import enemy
import fx
import game_framework
import game_world
import sound
import ui
from bullet import spawn_enemy_bullet
from state_machine import StateMachine, event_is

TOP_GAP = 240           # 보스는 보이는 화면 위쪽 끝에서 이만큼 아래에 선다 (위에 HP 바 자리)
ENTER_SPEED = 240       # 등장 속도 (다리 스크롤보다 느리지 않게)
LANES = 4               # 지옥불: 다리를 나누는 칸 수
LANE_W = (config.BRIDGE_R - config.BRIDGE_L) / LANES
WALL_ROWS, WALL_INTERVAL = 4, 0.95
WALL_GAP = 130          # 탄막 벽의 틈 (중심에서 좌우로)


def lane_x(i):
    return config.BRIDGE_L + LANE_W * (i + 0.5)


class Enter:
    @staticmethod
    def enter(b, e):
        pass

    @staticmethod
    def exit(b, e):
        pass

    @staticmethod
    def do(b):
        b.y -= ENTER_SPEED * game_framework.frame_time
        if b.y <= b.home_y:
            b.y = b.home_y
            b.sm.add_event(('ARRIVED', 0))

    @staticmethod
    def draw(b):
        b.draw_body()


class Idle:
    @staticmethod
    def enter(b, e):
        b.t = 0.0

    @staticmethod
    def exit(b, e):
        pass

    @staticmethod
    def do(b):
        b.t += game_framework.frame_time
        b.bob()
        if b.t >= 0.6 / b.speed_scale:
            b.sm.add_event(('TIMEOUT', 0))

    @staticmethod
    def draw(b):
        b.draw_body()


class Warn:
    """공격 전 경고: 어떤 패턴인지 바닥/보스 표시로 알려 준다."""
    DURATION = 1.1

    @staticmethod
    def enter(b, e):
        b.t = 0.0
        b.pattern = b.patterns[b.pattern_i % len(b.patterns)]
        b.pattern_i += 1
        if b.pattern == 'slam':
            sq = game_world.player
            b.warn_x = sq.x if sq else config.W / 2          # 경고 위치 고정 → 피할 수 있다
        elif b.pattern == 'hell':
            b.choose_safe_lane()
        sound.play('warning')

    @staticmethod
    def exit(b, e):
        pass

    @staticmethod
    def do(b):
        b.t += game_framework.frame_time
        b.bob()
        if b.t >= (1.5 if b.pattern == 'hell' else Warn.DURATION) / b.speed_scale:
            b.sm.add_event(('TIMEOUT', 0))

    @staticmethod
    def draw(b):
        blink = 0.25 + 0.2 * math.sin(b.t * 22)
        if b.pattern == 'slam':
            top = b.y - 110
            ui.draw_img('warning.png', b.warn_x, top / 2, b.SLAM_W, top, alpha=blink)
        elif b.pattern == 'hell':
            top = camera.view_h()
            for i in range(LANES):
                if i == b.safe_lane:
                    ui.draw_img('px_green.png', lane_x(i), top / 2, LANE_W - 8, top, alpha=0.5)
                    for edge in (-1, 1):             # 안전한 칸의 밝은 테두리
                        ui.draw_img('px_green.png', lane_x(i) + edge * (LANE_W / 2 - 6), top / 2, 8, top)
                else:
                    ui.draw_img('warning.png', lane_x(i), top / 2, LANE_W - 8, top, alpha=blink)
        else:                                               # 부채꼴/소환/탄막 벽은 보스 주위가 깜빡
            ui.draw_img('fx_pop_red.png', b.x, b.y, 290 + 20 * math.sin(b.t * 18), 290, alpha=blink + 0.3)
        b.draw_body()
        text = assets.image('t_warn_%s.png' % b.pattern)        # 화면이 줄어도 같은 크기로 보이게
        ui.draw_img('t_warn_%s.png' % b.pattern, config.W / 2, 400, text.w / camera.zoom, text.h / camera.zoom,
                    alpha=min(1.0, blink + 0.5))


class Attack:
    @staticmethod
    def enter(b, e):
        b.t = 0.0
        b.volley = 0
        b.mouth = 0.35
        if b.pattern == 'slam':
            b.do_slam()
        elif b.pattern == 'summon':
            b.do_summon()
        elif b.pattern == 'hell':
            b.do_hell()
        elif b.pattern == 'wall':
            b.start_wall()

    @staticmethod
    def exit(b, e):
        pass

    @staticmethod
    def do(b):
        dt = game_framework.frame_time
        b.t += dt
        b.mouth = max(b.mouth, 0.2)
        if b.pattern == 'fan' and b.volley < 3 and b.t >= b.volley * 0.55 / b.speed_scale:
            b.do_fan()
            b.volley += 1
        if b.pattern == 'wall' and b.volley < WALL_ROWS and b.t >= b.volley * WALL_INTERVAL:
            b.do_wall_row()
            b.volley += 1
        if b.pattern == 'wall':                 # 줄 간격은 피할 시간이 필요하므로 빨라지지 않는다
            limit = WALL_ROWS * WALL_INTERVAL
        else:
            limit = {'slam': 0.4, 'fan': 1.7, 'summon': 0.6, 'hell': 0.6}[b.pattern] / b.speed_scale
        if b.t >= limit:
            b.sm.add_event(('TIMEOUT', 0))

    @staticmethod
    def draw(b):
        if b.pattern == 'hell':                 # 타오르는 불기둥
            top = camera.view_h()
            for i in range(LANES):
                if i != b.safe_lane:
                    ui.draw_img('px_red.png', lane_x(i), top / 2, LANE_W - 20 * b.t, top,
                                alpha=max(0.0, 0.75 - b.t))
        b.draw_body()


class Cooldown:
    @staticmethod
    def enter(b, e):
        b.t = 0.0

    @staticmethod
    def exit(b, e):
        pass

    @staticmethod
    def do(b):
        b.t += game_framework.frame_time
        b.bob()
        if b.t >= b.cooldown / b.speed_scale:
            b.sm.add_event(('TIMEOUT', 0))

    @staticmethod
    def draw(b):
        b.draw_body()


class Shift:
    """페이즈 전환: 화면이 뒤틀리면서 줄어들고, 보스는 멀어진 다리 끝으로 물러난다. (무적)"""
    DURATION = 3.4

    @staticmethod
    def enter(b, e):
        b.t = 0.0
        b.from_x, b.from_y = b.x, b.y
        b.max_hp = int(b.max_hp * b.next_phase.get('hp_mult', 1.0))   # 2페이즈의 체력
        for layer in (1, 2):                     # 남은 졸개와 적 탄은 사라진다
            for o in list(game_world.objects_in(layer)):
                if getattr(o, 'is_enemy', False) or o.__class__.__name__ == 'EnemyBullet':
                    fx.pop(o.x, o.y, 'white', 50)
                    game_world.remove_object(o)
        fx.flash(0.85)
        fx.banner('t_phase2.png', 360, Shift.DURATION)
        sound.play('boss_die')

    @staticmethod
    def do(b):
        dt = game_framework.frame_time
        b.t += dt
        p = min(1.0, b.t / Shift.DURATION)
        k = min(1.0, max(0.0, (p - 0.2) / 0.65))
        k = k * k * (3 - 2 * k)                  # 부드럽게 시작하고 끝난다
        camera.set_zoom(1.0 - (1.0 - camera.MIN_ZOOM) * k)
        camera.wave = 34 * math.sin(math.pi * p)
        if p >= 0.5:
            b.image = assets.image(b.next_phase['sprite'])
            b.hp = b.max_hp * min(1.0, (p - 0.5) / 0.45)        # 체력이 다시 차오른다
        b.x = b.from_x + (config.W / 2 - b.from_x) * k
        b.y = b.from_y + (camera.view_h() - TOP_GAP - 20 - b.from_y) * k
        b.mouth = 0.2 if int(b.t * 6) % 2 else 0.0
        if int(b.t * 10) != int((b.t - dt) * 10):
            fx.pop(b.x + random.randint(-120, 120), b.y + random.randint(-120, 120), 'red', 80)
        if b.t >= Shift.DURATION:
            b.sm.add_event(('TIMEOUT', 0))

    @staticmethod
    def exit(b, e):
        camera.wave = 0.0
        b.start_next_phase()

    @staticmethod
    def draw(b):
        b.draw_body(dx=7 * math.sin(b.t * 55))


class Dead:
    DURATION = 1.6

    @staticmethod
    def enter(b, e):
        b.t = 0.0
        fx.flash(0.7)
        sound.play('boss_die')

    @staticmethod
    def exit(b, e):
        pass

    @staticmethod
    def do(b):
        b.t += game_framework.frame_time
        if int(b.t * 14) != int((b.t - game_framework.frame_time) * 14):
            fx.pop(b.x + random.randint(-80, 80), b.y + random.randint(-80, 80), random.choice(['red', 'white']), 90)
        if b.t >= Dead.DURATION:
            game_world.remove_object(b)

    @staticmethod
    def draw(b):
        shake = 6 * math.sin(b.t * 60)
        b.draw_body(alpha=max(0.0, 1 - b.t / Dead.DURATION), dx=shake)


class Boss:
    SIZE = 250
    SLAM_W = 320

    def __init__(self, cfg):
        self.x = config.W / 2
        self.y = camera.view_h() + 160
        self.home_y = camera.view_h() - TOP_GAP
        self.phase = 1
        self.next_phase = cfg.get('phase2')                # 2페이즈 설정 (최종 보스만)
        self.safe_lane = 0
        self.gap_x = self.x
        self.sway_t = 0.0
        self.max_hp = cfg['hp']
        self.hp = self.max_hp
        self.patterns = cfg['patterns']
        self.cooldown = cfg.get('cooldown', 1.5)
        self.slam_base = cfg.get('slam_base', 8)           # 내려찍기 기본 피해
        self.slam_ratio = cfg.get('slam_ratio', 0.1)       # 병사 수 비례 피해
        self.fan_count = cfg.get('fan_count', 7)
        self.summon_kinds = cfg.get('summon', ['grunt'])
        self.summon_hp = cfg.get('summon_hp', 1.0)
        self.final = cfg.get('final', False)
        self.pattern = self.patterns[0]
        self.pattern_i = 0
        self.warn_x = self.x
        self.aim = 0.0
        self.t = 0.0
        self.mouth = 0.0
        self.hit_t = 0.0
        self.bob_t = 0.0
        self.speed_scale = 1.0
        self.image = assets.image(cfg.get('sprite', 'boss.png'))
        self.sm = StateMachine(self)
        self.sm.start(Enter)
        self.sm.set_transitions({
            Enter: {event_is('ARRIVED'): Idle},
            Idle: {event_is('TIMEOUT'): Warn, event_is('PHASE'): Shift, event_is('DIED'): Dead},
            Warn: {event_is('TIMEOUT'): Attack, event_is('PHASE'): Shift, event_is('DIED'): Dead},
            Attack: {event_is('TIMEOUT'): Cooldown, event_is('PHASE'): Shift, event_is('DIED'): Dead},
            Cooldown: {event_is('TIMEOUT'): Idle, event_is('PHASE'): Shift, event_is('DIED'): Dead},
            Shift: {event_is('TIMEOUT'): Idle},
            Dead: {},
        })

    def arrived(self):
        return self.sm.cur_state is not Enter

    def is_dying(self):
        return self.sm.cur_state is Dead

    def state_name(self):
        return self.sm.cur_state.__name__

    def has_next_phase(self):
        return self.next_phase is not None and self.phase == 1

    def start_next_phase(self):
        info = self.next_phase
        self.phase = 2
        self.hp = self.max_hp
        self.patterns = info['patterns']
        self.pattern_i = 0
        self.cooldown = info.get('cooldown', self.cooldown)
        self.fan_count = info.get('fan_count', self.fan_count)
        self.speed_scale = info.get('speed', 1.2)
        self.image = assets.image(info['sprite'])
        camera.set_zoom(camera.MIN_ZOOM)
        self.x = config.W / 2
        self.home_y = self.y = camera.view_h() - TOP_GAP - 20
        self.bob_t = self.sway_t = 0.0

    # ---- 갱신
    def update(self):
        dt = game_framework.frame_time
        self.hit_t = max(0.0, self.hit_t - dt)
        self.mouth = max(0.0, self.mouth - dt)
        # HP 50% 이하: 패턴 속도 증가 (2페이즈가 있는 보스는 대신 페이즈가 바뀐다)
        if self.next_phase is None and self.speed_scale == 1.0 and 0 < self.hp <= self.max_hp * 0.5:
            self.speed_scale = 1.4
            fx.banner('t_rage.png', 380, 1.2)
        self.sm.update()

    def bob(self):
        dt = game_framework.frame_time
        self.bob_t += dt * 3
        self.y = self.home_y + 6 * math.sin(self.bob_t)
        if self.phase == 2:                                 # 2페이즈: 좌우로 날아다닌다
            self.sway_t += dt
            self.x = config.W / 2 + 230 * math.sin(self.sway_t * 0.8)

    # ---- 2페이즈 패턴
    def choose_safe_lane(self):
        """지금 있는 칸이 아닌, 제때 갈 수 있는 칸 하나를 안전한 칸으로."""
        sq = game_world.player
        x = sq.x if sq else config.W / 2
        current = int((x - config.BRIDGE_L) // LANE_W)
        near = [i for i in range(LANES) if i != current and abs(lane_x(i) - x) <= LANE_W * 2.2]
        self.safe_lane = random.choice(near) if near else current

    def do_hell(self):
        """지옥불: 안전한 칸 밖에 중심이 있으면 큰 피해."""
        fx.flash(0.4)
        camera.pulse(16, 0.5)
        sound.play('boss_slam')
        for i in range(LANES):
            if i != self.safe_lane:
                for y in (170, 380, 590):
                    fx.pop(lane_x(i) + random.randint(-40, 40), y + random.randint(-60, 60), 'red', 130)
        sq = game_world.player
        if sq and sq.n > 0 and abs(sq.x - lane_x(self.safe_lane)) > LANE_W / 2:
            sq.take(max(15, int(sq.n * 0.2)))

    def start_wall(self):
        sq = game_world.player
        self.gap_x = sq.x if sq else config.W / 2
        camera.pulse(11, 0.7)
        self.do_wall_row()
        self.volley = 1

    def do_wall_row(self):
        """다리 폭을 채우는 탄 한 줄. 틈은 앞줄에서 조금씩 옮겨 간다."""
        lo, hi = config.BRIDGE_L + 150, config.BRIDGE_R - 150
        step = random.uniform(110, 180) * random.choice([-1, 1])
        if not lo <= self.gap_x + step <= hi:
            step = -step
        self.gap_x = max(lo, min(hi, self.gap_x + step))
        sq = game_world.player
        damage = max(1, int(sq.n * 0.012)) if sq else 1
        x = config.BRIDGE_L + 24
        while x < config.BRIDGE_R - 10:
            if abs(x - self.gap_x) >= WALL_GAP:
                spawn_enemy_bullet(x, self.y - 70, 0, -300, damage)
            x += 46
        sound.play('warning')

    # ---- 패턴
    def do_slam(self):
        """내려찍기: 경고 구역과 겹치는 만큼 병사 감소."""
        fx.flash(0.35)
        fx.pop(self.warn_x, 300, 'white', 220)
        sound.play('boss_slam')
        sq = game_world.player
        if not sq or sq.n <= 0:
            return
        r = sq.radius()
        lo = max(sq.x - r, self.warn_x - self.SLAM_W / 2)
        hi = min(sq.x + r, self.warn_x + self.SLAM_W / 2)
        frac = max(0.0, hi - lo) / (2 * r)
        if frac > 0.08:                                     # 살짝 걸친 정도는 피한 것으로
            sq.take(max(1, math.ceil(frac * (self.slam_base + sq.n * self.slam_ratio))))

    def do_fan(self):
        """부채꼴 탄막. 첫 발 때 병사 쪽을 겨냥하고 방향을 고정하므로, 옆으로 크게 움직이면 피할 수 있다."""
        n = self.fan_count
        sq = game_world.player
        damage = max(1, int(sq.n * 0.012)) if sq else 1
        sx, sy = self.x, self.y - 90
        if self.volley == 0:
            self.aim = math.atan2((sq.x if sq else sx) - sx, sy - config.SQUAD_Y)
        offset = 0.5 if self.volley % 2 else 0.0           # 번갈아 엇갈리게
        for i in range(n):
            ang = self.aim + math.radians(-26 + 52 * (i + offset) / (n - 1 + offset))
            sp = 240
            spawn_enemy_bullet(sx, sy, math.sin(ang) * sp, -math.cos(ang) * sp, damage)

    def do_summon(self):
        count = 8
        for i in range(count):
            x = config.BRIDGE_L + 70 + (config.BRIDGE_R - config.BRIDGE_L - 140) * i / (count - 1)
            kind = self.summon_kinds[i % len(self.summon_kinds)]
            y = self.y - 120 - (i % 2) * 24
            if kind == 'grunt':
                enemy.add_enemy(enemy.Grunt(x, y, self.summon_hp, march=110))
            else:
                enemy.add_enemy(enemy.KINDS[kind](x, y, self.summon_hp))

    # ---- 그리기
    def draw_body(self, alpha=1.0, dx=0.0):
        frame = 1 if self.mouth > 0 else 0
        s = self.SIZE * (1.04 if self.hit_t > 0 else 1.0)
        if alpha < 1.0:
            self.image.opacify(alpha)
        self.image.clip_draw(frame * 220, 0, 220, 220, self.x + dx, self.y, s, s)
        if alpha < 1.0:
            self.image.opacify(1.0)

    def draw(self):
        self.sm.draw()                       # 체력 바는 HUD 가 화면 위쪽에 그린다

    def get_bb(self):
        r = self.SIZE * 0.45
        return self.x - r, self.y - r, self.x + r, self.y + r

    def damage(self, amount):
        """총알·레이저에 맞았을 때."""
        if not self.arrived() or self.is_dying() or self.sm.cur_state is Shift:
            return
        self.hit_t = 0.06
        sound.play('boss_hit')
        self.hp = max(0, self.hp - amount)
        if self.hp <= 0:                          # 2페이즈가 남아 있으면 쓰러지는 대신 변신
            self.sm.handle_event(('PHASE' if self.has_next_phase() else 'DIED', 0))

    def handle_collision(self, group, other):
        if group == 'bullet:boss':
            self.damage(other.damage)
