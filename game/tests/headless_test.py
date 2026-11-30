"""헤드리스(창 없이) 자동 플레이 테스트 + 스크린샷.

   python tests/headless_test.py              1~6 스테이지를 봇이 이어서 플레이 (업그레이드 구매 포함)
   python tests/headless_test.py 3 6          특정 스테이지만
   python tests/headless_test.py --flow       메뉴·화면 전환 테스트 (키보드·마우스 입력 흉내)
   BOT_NOISE=0.2 python tests/headless_test.py     실수하는 봇

스크린샷은 임시 폴더의 shots/ 에 저장된다 (Pillow 필요). 실제 저장 파일(save.json)은 건드리지 않는다.
"""
import ctypes
import json
import os
import pickle
import random
import sys
import tempfile

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_RENDER_DRIVER', 'software')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

import sdl2
from PIL import Image
from pico2d import open_canvas, hide_lattice
import pico2d.pico2d as p2

import config
open_canvas(config.W, config.H)
hide_lattice()

import game_framework, game_world, play_mode, result_mode, save_data, sound, title_mode
import ending_mode, stage_mode, upgrade_mode
from gate import Gate, FLIP_HITS, TRIPLE_HITS
import boss as boss_module
import camera

save_data.PATH = os.path.join(tempfile.gettempdir(), 'test_save.pickle')
save_data.LEGACY_PATH = os.path.join(tempfile.gettempdir(), 'test_save_legacy.json')
for _p in (save_data.PATH, save_data.LEGACY_PATH):
    if os.path.exists(_p):
        os.remove(_p)
OUT = os.path.join(tempfile.gettempdir(), 'shots')
os.makedirs(OUT, exist_ok=True)
sound.init()

NOISE = float(os.environ.get('BOT_NOISE', '0'))
_hold = [0, 0]


def shot(name):
    game_framework.stack[-1].draw()
    W, H = config.W, config.H
    buf = ctypes.create_string_buffer(W * H * 4)
    sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_ABGR8888, buf, W * 4)
    Image.frombuffer('RGBA', (W, H), buf, 'raw', 'RGBA', 0, 1).convert('RGB').save(os.path.join(OUT, name + '.png'))


# ---------------------------------------------------------------- 봇
def bot(sq):
    if NOISE:
        if _hold[0] > 0:
            _hold[0] -= 1
            sq.dir = _hold[1]
            return
        _hold[0] = random.randint(8, 20)
    _bot(sq)
    if NOISE:
        _hold[1] = sq.dir if random.random() > NOISE else random.choice([-1, 0, 1])
        sq.dir = _hold[1]


def _bot(sq):
    """간단한 규칙 기반 봇: 게이트 선택 → 보급 상자 → 적 쪽으로 정렬. 보스 경고와 적 탄은 피한다."""
    boss = game_world.boss
    things = game_world.objects_in(1)
    target, lo, hi = None, config.BRIDGE_L, config.BRIDGE_R
    gates = [g for g in things if g.__class__.__name__ == 'Gate' and not g.used and g.y > sq.y - 50]
    gates.sort(key=lambda g: g.y)
    if gates and gates[0].y < 700:
        pair = [g for g in gates if abs(g.y - gates[0].y) < 5]
        best = max(pair, key=lambda g: g.apply(sq.n))
        # ÷ 게이트는 시간이 남았으면 쏴서 × 로 뒤집는다
        rate = len(sq.soldiers['normal']) / 1.5 + min(8, len(sq.soldiers['mg'])) / 0.12 + 40 * len(sq.soldiers['robot'])
        for g in pair:
            left = (g.y - sq.y - 200) / max(1.0, game_world.scroll_speed)
            if g.op == 'div' and (FLIP_HITS - g.hits) < rate * left * 0.8:
                best = g
        target = best.x
        if gates[0].y < sq.y + 200:                      # 통과 직전에는 고른 쪽을 벗어나지 않는다
            lo, hi = best.x - best.W / 2 + 10, best.x + best.W / 2 - 10
    if target is None:
        crates = [c for c in things if c.__class__.__name__ == 'SupplyCrate' and c.y > sq.y]
        if crates:
            target = crates[0].x
    if target is None:
        en = [e for e in things if getattr(e, 'is_enemy', False) and e.y > sq.y]
        if en:
            en.sort(key=lambda e: e.y)
            target = en[0].x
        elif boss:
            target = boss.x
    if target is None:
        target = sq.x

    # 위험 회피: 후보 위치까지 가는 길에 맞게 될 탄을 세어, 가장 안전하면서 목표에 가까운 곳으로
    r = sq.hit_radius()
    bullets = [(o.x, o.y, o.vx, o.vy - game_world.scroll_speed) for o in game_world.objects_in(2)
               if o.__class__.__name__ == 'EnemyBullet']
    slam = None
    if boss and boss.arrived() and boss.state_name() == 'Warn' and boss.pattern == 'slam':
        slam = boss.warn_x

    safe = None                                            # 지옥불: 안전한 칸으로
    if boss and boss.arrived() and boss.state_name() == 'Warn' and boss.pattern == 'hell':
        safe = boss_module.lane_x(boss.safe_lane)

    def score(x):
        hits = set()
        for step_no in range(1, 17):
            t = step_no * 0.07
            px = sq.x + max(-560 * t, min(560 * t, x - sq.x))
            for i, (bx, by, vx, vy) in enumerate(bullets):
                if abs(by + vy * t - sq.y) < r + 12 and abs(bx + vx * t - px) < r + 12:
                    hits.add(i)
        danger = len(hits)
        if slam is not None:
            overlap = boss.SLAM_W / 2 + sq.radius() * 0.9 - abs(x - slam)
            if overlap > 0:
                danger += 5 + overlap / 50
        if safe is not None and abs(x - safe) > boss_module.LANE_W / 2 - 15:
            danger += 8 + abs(x - safe) / 100
        return danger * 2000 + abs(x - target)

    margin = min(sq.radius() * 0.75, 110)
    if safe is not None:
        target = safe
    xs = [x for x in range(int(config.BRIDGE_L + margin), int(config.BRIDGE_R - margin) + 1, 25) if lo <= x <= hi]
    if lo <= target <= hi:
        xs.append(max(config.BRIDGE_L + margin, min(config.BRIDGE_R - margin, target)))
    goal = min(xs, key=score) if xs else target
    dx = goal - sq.x
    sq.dir = 0 if abs(dx) < 8 else (1 if dx > 0 else -1)


def run_stage(n, shots=True, max_sec=200):
    play_mode.stage_no = n
    game_framework.change_mode(play_mode) if game_framework.stack else None
    if not game_framework.stack:
        game_framework.stack.append(play_mode)
        play_mode.init()
    game_framework.frame_time = 1 / 60
    frame, taken = 0, set()
    stats = {'boss_start': None, 'at_boss': None, 'taken': 0}

    def take(tag, cond):
        if shots and tag not in taken and cond:
            taken.add(tag)
            shot('s%d_%s' % (n, tag))

    while game_framework.stack[-1] is play_mode and frame < max_sec * 60:
        sq = play_mode.squad
        bot(sq)
        bullets = [o for o in game_world.objects_in(2) if o.__class__.__name__ == 'EnemyBullet']
        play_mode.update()
        frame += 1
        if game_framework.stack[-1] is not play_mode:
            break
        b = game_world.boss
        things = game_world.objects_in(1)
        if b and stats['boss_start'] is None and b.arrived():
            stats['boss_start'], stats['at_boss'] = frame, sq.n
        stats['taken'] += sum(1 for o in bullets if o._removed and abs(o.y - sq.y) < 100)
        if shots:
            take('start', frame == 60)
            take('gate', any(g.__class__.__name__ == 'Gate' and not g.used and 430 < g.y < 520 for g in things))
            take('crate', any(c.__class__.__name__ == 'SupplyCrate' and 380 < c.y < 520 for c in things))
            take('enemy', frame > 600 and sum(1 for e in things if getattr(e, 'is_enemy', False) and 300 < e.y < 700) >= 5)
            for kind in ('Shield', 'Bomber', 'Splitter', 'Shooter', 'Charger'):
                take(kind.lower(), any(e.__class__.__name__ == kind and 330 < e.y < 520 for e in things))
            take('gold', any(g.__class__.__name__ == 'Gate' and g.op == 'mul' and g.value == 3 and not g.used
                             and 300 < g.y < 600 for g in things))
            take('x2bar', any(g.__class__.__name__ == 'Gate' and g.op == 'mul' and g.value == 2 and g.hits > 60
                              and not g.used and g.y < 560 for g in things))
            counts = sq.counts()
            take('mg', counts['mg'] >= 8 and counts['robot'] == 0 and frame % 30 == 0)
            take('robot', counts['robot'] >= 1 and sq.laser_on() and frame % 11 == 0)
            take('robot2', counts['robot'] >= 2 and sq.laser_on() and frame % 11 == 0)
            if b and n == config.LAST_STAGE:
                take('shift', b.state_name() == 'Shift' and b.t > 1.5)
                take('p2_idle', b.phase == 2 and b.state_name() == 'Cooldown')
                take('p2_hell', b.phase == 2 and b.pattern == 'hell' and b.state_name() == 'Warn' and b.t > 0.4)
                take('p2_fire', b.phase == 2 and b.pattern == 'hell' and b.state_name() == 'Attack' and b.t > 0.12)
                take('p2_wall', b.phase == 2 and b.pattern == 'wall' and b.state_name() == 'Attack' and b.t > 2.2)
            if b and b.arrived():
                take('boss_warn', b.state_name() == 'Warn' and b.pattern == 'slam' and b.t > 0.3)
                take('boss_fan', b.pattern == 'fan' and b.state_name() == 'Attack' and b.t > 0.9)
                take('boss_fight', b.hp < b.max_hp * 0.6 and b.state_name() == 'Idle')
    t = frame / 60
    boss_t = (frame - stats['boss_start']) / 60 if stats['boss_start'] else 0
    return t, boss_t, stats


def auto_upgrade():
    while True:
        options = [k for k in save_data.UPGRADES
                   if save_data.level(k) < save_data.MAX_LEVEL and save_data.game_state().coins >= save_data.upgrade_cost(k)]
        if not options:
            return
        save_data.try_upgrade(min(options, key=save_data.level))


def campaign(stages, shots):
    save_data.set_state(save_data.GameState())
    ok = True
    for n in stages:
        t, boss_t, st = run_stage(n, shots)
        mode = game_framework.stack[-1]
        if mode is result_mode:
            res = result_mode.kind
            print('stage %d  %-8s  time %5.1fs  boss %5.1fs  at_boss %5s  left %5d  peak %5d  bullets_hit %d  coins +%d'
                  % (n, res, t, boss_t, st['at_boss'], result_mode.remaining, result_mode.peak, st['taken'],
                     result_mode.coins))
            if shots:
                result_mode.t = 1.0
                shot('s%d_result' % n)
        else:
            res = 'timeout'
            print('stage %d  timeout  squad %d' % (n, play_mode.squad.n))
        ok &= res == 'clear'
        auto_upgrade()
    return ok


# ---------------------------------------------------------------- 화면 전환 테스트
def push(kind, key=None, x=0, y=0):
    e = sdl2.SDL_Event()
    e.type = kind
    if kind in (sdl2.SDL_KEYDOWN, sdl2.SDL_KEYUP):
        e.key.keysym.sym = key
    elif kind in (sdl2.SDL_MOUSEBUTTONDOWN, sdl2.SDL_MOUSEBUTTONUP):
        e.button.button, e.button.x, e.button.y = 1, x, y
    elif kind == sdl2.SDL_MOUSEMOTION:
        e.motion.x, e.motion.y = x, y
    sdl2.SDL_PushEvent(ctypes.byref(e))


def step(frames=1):
    for _ in range(frames):
        game_framework.stack[-1].handle_events()
        game_framework.stack[-1].update()
        game_framework.stack[-1].draw()


def key(k):
    push(sdl2.SDL_KEYDOWN, k)
    step()
    push(sdl2.SDL_KEYUP, k)
    step()


def click(x, y):
    """캔버스 좌표(아래가 0)를 클릭."""
    push(sdl2.SDL_MOUSEBUTTONDOWN, x=int(x), y=int(config.H - 1 - y))
    push(sdl2.SDL_MOUSEBUTTONUP, x=int(x), y=int(config.H - 1 - y))
    step()


def at(mode, what):
    assert game_framework.stack[-1] is mode, '%s: 현재 화면 %s, 기대 %s' % (
        what, game_framework.stack[-1].__name__, mode.__name__)
    print('  ok', what)


def flow():
    K = sdl2
    game_framework.frame_time = 1 / 60
    save_data.set_state(save_data.GameState())
    save_data.save()
    sdl2.SDL_PumpEvents()
    sdl2.SDL_FlushEvents(sdl2.SDL_FIRSTEVENT, sdl2.SDL_LASTEVENT)
    game_framework.stack[:] = [title_mode]
    title_mode.init()
    step(30)
    shot('ui_title')
    at(title_mode, '타이틀 시작')

    save_data.game_state().coins = 500
    save_data.save()
    click(config.CENTER_X, 710)                                   # 제목 클릭: 아무 일도 없어야 한다
    at(title_mode, '제목 클릭 → 그대로')
    assert save_data.game_state().coins == 500
    click(config.CENTER_X, 58)
    assert save_data.game_state().coins == 500, '한 번 클릭으로는 초기화되지 않아야 함'
    shot('ui_title_reset_confirm')
    click(config.CENTER_X, 58)
    assert save_data.game_state().coins == 0
    print('  ok 두 번 눌러야 초기화')

    click(config.CENTER_X, 285)
    at(stage_mode, '스테이지 선택 진입')
    shot('ui_stage_select')
    click(config.UI_X + 380, 600)                                   # 잠긴 2스테이지
    at(stage_mode, '잠긴 스테이지는 시작 불가')
    key(K.SDLK_ESCAPE)
    at(title_mode, 'ESC → 타이틀')

    save_data.game_state().coins = 1000
    save_data.save()
    click(config.CENTER_X, 220)
    at(upgrade_mode, '업그레이드 진입')
    click(config.CENTER_X, 545)
    key(K.SDLK_2)
    key(K.SDLK_3)
    assert [save_data.level(k) for k in save_data.UPGRADES] == [1, 1, 1] and save_data.game_state().coins == 700
    shot('ui_upgrade')
    save_data.load()
    assert save_data.level('fire') == 1, '저장 후 다시 불러와도 유지'
    print('  ok 업그레이드 구매·저장')
    key(K.SDLK_ESCAPE)
    at(title_mode, '업그레이드 → 타이틀')

    key(K.SDLK_RETURN)
    at(play_mode, 'Enter → 게임 시작')
    assert play_mode.squad.n == 15
    push(K.SDL_KEYDOWN, K.SDLK_LEFT)
    step(20)
    assert play_mode.squad.x < 420
    key(K.SDLK_ESCAPE)
    assert play_mode.paused
    d = game_world.distance
    step(30)
    assert game_world.distance == d, '일시정지 중에는 멈춤'
    shot('ui_pause')
    key(K.SDLK_r)
    assert not play_mode.paused and play_mode.squad.dir == 0
    print('  ok 일시정지 / 계속하기 / 눌린 키 해제')
    push(K.SDL_MOUSEBUTTONDOWN, x=800, y=600)
    step(30)
    assert play_mode.squad.x > 700, '마우스 드래그 이동'
    push(K.SDL_MOUSEBUTTONUP, x=800, y=600)
    step()
    key(K.SDLK_m)
    assert save_data.game_state().muted
    key(K.SDLK_m)
    assert not save_data.game_state().muted
    print('  ok 드래그 / 음소거')

    play_mode.squad.take(10 ** 9)                          # 전멸
    step(100)
    at(result_mode, '병사 0명 → 게임 오버')
    assert result_mode.kind == 'gameover'
    result_mode.t = 1.0
    shot('ui_gameover')
    key(K.SDLK_DOWN)
    key(K.SDLK_RETURN)
    at(upgrade_mode, '게임 오버 → 업그레이드')
    assert upgrade_mode.retrying and upgrade_mode.next_stage == 1
    click(config.CENTER_X, 140)
    at(play_mode, '다시 도전')
    key(K.SDLK_ESCAPE)
    click(config.CENTER_X, 280)
    at(play_mode, '일시정지 → 처음부터 다시')
    assert not play_mode.paused and not sound._paused
    key(K.SDLK_ESCAPE)
    key(K.SDLK_ESCAPE)
    at(title_mode, '일시정지 → 타이틀')

    # 클리어 → 업그레이드 → 다음 스테이지
    key(K.SDLK_RETURN)
    game_world.distance = play_mode.cfg['boss_at']
    play_mode.events.clear()
    step(150)
    assert game_world.boss and game_world.boss.arrived()
    game_world.boss.hp = 0.5
    step(300)
    at(result_mode, '보스 처치 → 클리어')
    assert result_mode.kind == 'clear' and save_data.game_state().cleared_stage == 1
    step(60)
    shot('ui_clear')
    key(K.SDLK_RETURN)
    at(upgrade_mode, '클리어 → 업그레이드')
    shot('ui_upgrade_next')
    click(config.CENTER_X, 140)
    at(play_mode, '다음 스테이지')
    assert play_mode.stage_no == 2

    # 최종 보스 → 엔딩 → 타이틀
    play_mode.stage_no = config.LAST_STAGE
    play_mode.init()
    game_world.distance = play_mode.cfg['boss_at']
    play_mode.events.clear()
    step(150)
    shot('ui_final_boss')
    boss = game_world.boss
    assert camera.zoom == 1.0 and boss.phase == 1
    first_hp = boss.max_hp
    boss.damage(10 ** 12)                              # 1페이즈의 HP 를 다 깎으면 죽지 않고 변신
    assert boss.hp == 0 and boss.state_name() == 'Shift'
    boss.damage(10 ** 12)
    assert not boss.is_dying(), '전환 중에는 무적'
    step(100)
    shot('ui_shift')
    step(150)
    assert boss.phase == 2 and camera.zoom == camera.MIN_ZOOM and camera.view_h() > config.H * 1.3
    assert boss.y > 750, '다리가 길어져 보스가 멀어진다'
    assert boss.max_hp > first_hp * 2 and boss.hp > boss.max_hp * 0.9, (boss.hp, boss.max_hp)
    shot('ui_phase2')
    play_mode.squad.set_count(10 ** 6)                 # 마우스 위치는 줄어든 화면에 맞게 변환
    push(K.SDL_MOUSEBUTTONDOWN, x=600, y=700)
    step(60)
    assert abs(play_mode.squad.x - camera.to_world_x(600)) < 5, (play_mode.squad.x, camera.to_world_x(600))
    push(K.SDL_MOUSEBUTTONUP, x=600, y=700)
    step()
    print('  ok 2페이즈 전환 · 줌 · 마우스')
    boss.hp = 0.5
    boss.damage(1)
    step(150)
    at(result_mode, '최종 보스 처치')
    step(60)
    key(K.SDLK_RETURN)
    at(ending_mode, '엔딩 화면')
    step(140)
    shot('ui_ending')
    key(K.SDLK_RETURN)
    at(title_mode, '엔딩 → 타이틀')
    assert save_data.game_state().cleared_stage == config.LAST_STAGE
    shot('ui_title_after')

    # pickle 저장: 저장 → 불러오기, __getstate__ / __setstate__
    state = save_data.game_state()
    state.coins, state.fire_level = 1234, 4
    save_data.save()
    save_data.set_state(save_data.GameState())
    assert save_data.load().__getstate__() == state.__getstate__() and save_data.game_state() is not state
    with open(save_data.PATH, 'rb') as f:
        assert pickle.load(f).coins == 1234
    print('  ok pickle 저장·불러오기')
    fresh = save_data.GameState().__getstate__()
    for broken in (b'', b'not a pickle', pickle.dumps({'coins': 5}), pickle.dumps(state)[:20]):
        with open(save_data.PATH, 'wb') as f:
            f.write(broken)
        assert save_data.load().__getstate__() == fresh, broken
    odd = save_data.GameState()
    odd.coins, odd.start_level, odd.best_soldiers = 'abc', 99, 7
    with open(save_data.PATH, 'wb') as f:
        pickle.dump(odd, f)
    got = save_data.load()
    assert (got.coins, got.start_level, got.best_soldiers) == (0, 5, 7)
    print('  ok 손상된 저장 파일 처리')
    # 예전 save.json 기록 이어받기
    os.remove(save_data.PATH)
    legacy = {'coins': 1461, 'start_level': 5, 'fire_level': 5, 'power_level': 5,
              'best_soldiers': 12148, 'cleared_stage': 6, 'muted': False}
    with open(save_data.LEGACY_PATH, 'w') as f:
        json.dump(legacy, f)
    assert save_data.load().__getstate__() == legacy and os.path.exists(save_data.PATH)
    save_data.reset()
    assert save_data.load().__getstate__() == fresh, '초기화한 뒤에는 예전 기록이 되살아나지 않음'
    os.remove(save_data.LEGACY_PATH)
    print('  ok 예전 저장 기록 이어받기')
    # 게이트 단계: ÷2 → ×2 → ×3
    gate = Gate(340, 500, 'div', 2)
    for _ in range(FLIP_HITS - 1):
        gate.hit(1)
    assert gate.op == 'div'
    gate.hit(1)
    assert (gate.op, gate.value, gate.hits) == ('mul', 2, 0)
    for _ in range(TRIPLE_HITS - 1):
        gate.hit(1)
    assert gate.value == 2
    gate.hit(1)
    assert gate.value == 3 and gate.apply(100) == 300
    for _ in range(1000):
        gate.hit(1)
    assert gate.value == 3
    print('  ok ÷2 → ×2 → ×3')
    # 데모 모드: 전체 해금 + 저장 파일 불변
    before = open(save_data.PATH, 'rb').read()
    save_data.demo = True
    game_framework.change_mode(title_mode)
    assert all(save_data.stage_unlocked(n) for n in range(1, config.LAST_STAGE + 1))
    assert save_data.level('fire') == save_data.DEMO_LEVEL
    save_data.try_upgrade('fire')
    game_framework.change_mode(title_mode)
    assert save_data.level('fire') == save_data.DEMO_LEVEL + 1, '데모 진행은 실행 중에는 유지'
    assert open(save_data.PATH, 'rb').read() == before
    save_data.demo = False
    print('  ok 데모 모드')
    print('FLOW OK')


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--flow' in sys.argv:
        flow()
    else:
        stages = [int(a) for a in args] or list(range(1, config.LAST_STAGE + 1))
        ok = campaign(stages, '--noshots' not in sys.argv)
        print('ALL CLEAR' if ok else 'NOT ALL CLEARED')
