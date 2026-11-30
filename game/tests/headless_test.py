"""헤드리스(창 없이) 자동 플레이 테스트 + 스크린샷.

   python tests/headless_test.py              1~6 스테이지를 봇이 이어서 플레이 (업그레이드 구매 포함)
   python tests/headless_test.py 3 6          특정 스테이지만
   python tests/headless_test.py --flow       메뉴·화면 전환 테스트 (키보드·마우스 입력 흉내)
   BOT_NOISE=0.2 python tests/headless_test.py     실수하는 봇

스크린샷은 임시 폴더의 shots/ 에 저장된다 (Pillow 필요). 실제 저장 파일(save.json)은 건드리지 않는다.
"""
import ctypes
import os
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

save_data.PATH = os.path.join(tempfile.gettempdir(), 'test_save.json')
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
    """간단한 규칙 기반 봇: 보스 경고 회피 → 게이트 선택 → 무기 상자 → 적 쪽으로 정렬."""
    boss = game_world.boss
    target = None
    if boss and boss.arrived() and boss.state_name() in ('Warn', 'Attack') and boss.pattern == 'slam':
        lo, hi = config.BRIDGE_L + 40, config.BRIDGE_R - 40
        target = hi if boss.warn_x < config.W / 2 else lo
    things = game_world.objects_in(1)
    if target is None:
        gates = [g for g in things if g.__class__.__name__ == 'Gate' and not g.used and g.y > sq.y - 50]
        gates.sort(key=lambda g: g.y)
        if gates and gates[0].y < 620:
            pair = [g for g in gates if abs(g.y - gates[0].y) < 5]
            best = max(pair, key=lambda g: g.apply(sq.n) + (6 if g.op == 'div' else 0))
            target = best.x
    if target is None:
        crates = [c for c in things if c.__class__.__name__ == 'WeaponCrate']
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
        sq.dir = 0
    else:
        dx = target - sq.x
        sq.dir = 0 if abs(dx) < 8 else (1 if dx > 0 else -1)


def run_stage(n, shots=True, max_sec=200):
    play_mode.stage_no = n
    game_framework.change_mode(play_mode) if game_framework.stack else None
    if not game_framework.stack:
        game_framework.stack.append(play_mode)
        play_mode.init()
    game_framework.frame_time = 1 / 60
    frame, taken = 0, set()
    stats = {'boss_start': None, 'at_boss': None, 'weapon': 1}

    def take(tag, cond):
        if shots and tag not in taken and cond:
            taken.add(tag)
            shot('s%d_%s' % (n, tag))

    while game_framework.stack[-1] is play_mode and frame < max_sec * 60:
        sq = play_mode.squad
        bot(sq)
        play_mode.update()
        frame += 1
        if game_framework.stack[-1] is not play_mode:
            break
        b = game_world.boss
        things = game_world.objects_in(1)
        if b and stats['boss_start'] is None and b.arrived():
            stats['boss_start'], stats['at_boss'] = frame, sq.n
        stats['weapon'] = sq.weapon
        if shots:
            take('start', frame == 60)
            take('gate', any(g.__class__.__name__ == 'Gate' and not g.used and 430 < g.y < 520 for g in things))
            take('crate', any(c.__class__.__name__ == 'WeaponCrate' and 380 < c.y < 520 for c in things))
            take('enemy', frame > 600 and sum(1 for e in things if getattr(e, 'is_enemy', False) and 300 < e.y < 700) >= 5)
            for kind in ('Shield', 'Bomber', 'Splitter', 'Shooter', 'Charger'):
                take(kind.lower(), any(e.__class__.__name__ == kind and 330 < e.y < 520 for e in things))
            take('mg', sq.weapon == 2 and frame % 60 == 0 and frame > 1900)
            take('cannon', sq.weapon == 3 and frame % 7 == 0 and len(game_world.objects_in(2)) > 4)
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
                   if save_data.level(k) < save_data.MAX_LEVEL and save_data.data['coins'] >= save_data.upgrade_cost(k)]
        if not options:
            return
        save_data.try_upgrade(min(options, key=save_data.level))


def campaign(stages, shots):
    save_data.data = dict(save_data.DEFAULT)
    ok = True
    for n in stages:
        t, boss_t, st = run_stage(n, shots)
        mode = game_framework.stack[-1]
        if mode is result_mode:
            res = result_mode.kind
            print('stage %d  %-8s  time %5.1fs  boss %5.1fs  at_boss %4s  left %4d  peak %4d  weapon %d  coins +%d'
                  % (n, res, t, boss_t, st['at_boss'], result_mode.remaining, result_mode.peak, st['weapon'],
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
    save_data.data = dict(save_data.DEFAULT)
    save_data.save()
    sdl2.SDL_PumpEvents()
    sdl2.SDL_FlushEvents(sdl2.SDL_FIRSTEVENT, sdl2.SDL_LASTEVENT)
    game_framework.stack[:] = [title_mode]
    title_mode.init()
    step(30)
    shot('ui_title')
    at(title_mode, '타이틀 시작')

    save_data.data['coins'] = 500
    save_data.save()
    click(270, 710)                                   # 제목 클릭: 아무 일도 없어야 한다
    at(title_mode, '제목 클릭 → 그대로')
    assert save_data.data['coins'] == 500
    click(270, 58)
    assert save_data.data['coins'] == 500, '한 번 클릭으로는 초기화되지 않아야 함'
    shot('ui_title_reset_confirm')
    click(270, 58)
    assert save_data.data['coins'] == 0
    print('  ok 두 번 눌러야 초기화')

    click(270, 285)
    at(stage_mode, '스테이지 선택 진입')
    shot('ui_stage_select')
    click(380, 600)                                   # 잠긴 2스테이지
    at(stage_mode, '잠긴 스테이지는 시작 불가')
    key(K.SDLK_ESCAPE)
    at(title_mode, 'ESC → 타이틀')

    save_data.data['coins'] = 1000
    save_data.save()
    click(270, 220)
    at(upgrade_mode, '업그레이드 진입')
    click(270, 545)
    key(K.SDLK_2)
    key(K.SDLK_3)
    assert [save_data.level(k) for k in save_data.UPGRADES] == [1, 1, 1] and save_data.data['coins'] == 700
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
    assert play_mode.squad.x < 250
    key(K.SDLK_ESCAPE)
    assert play_mode.paused
    d = game_world.distance
    step(30)
    assert game_world.distance == d, '일시정지 중에는 멈춤'
    shot('ui_pause')
    key(K.SDLK_r)
    assert not play_mode.paused and play_mode.squad.dir == 0
    print('  ok 일시정지 / 계속하기 / 눌린 키 해제')
    push(K.SDL_MOUSEBUTTONDOWN, x=400, y=600)
    step(30)
    assert play_mode.squad.x > 300, '마우스 드래그 이동'
    push(K.SDL_MOUSEBUTTONUP, x=400, y=600)
    step()
    key(K.SDLK_m)
    assert save_data.data['muted']
    key(K.SDLK_m)
    assert not save_data.data['muted']
    print('  ok 드래그 / 음소거')

    play_mode.squad.take(999)                          # 전멸
    step(100)
    at(result_mode, '병사 0명 → 게임 오버')
    assert result_mode.kind == 'gameover'
    result_mode.t = 1.0
    shot('ui_gameover')
    key(K.SDLK_DOWN)
    key(K.SDLK_RETURN)
    at(upgrade_mode, '게임 오버 → 업그레이드')
    assert upgrade_mode.retrying and upgrade_mode.next_stage == 1
    click(270, 140)
    at(play_mode, '다시 도전')
    key(K.SDLK_ESCAPE)
    click(270, 280)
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
    assert result_mode.kind == 'clear' and save_data.data['cleared_stage'] == 1
    step(60)
    shot('ui_clear')
    key(K.SDLK_RETURN)
    at(upgrade_mode, '클리어 → 업그레이드')
    shot('ui_upgrade_next')
    click(270, 140)
    at(play_mode, '다음 스테이지')
    assert play_mode.stage_no == 2

    # 최종 보스 → 엔딩 → 타이틀
    play_mode.stage_no = config.LAST_STAGE
    play_mode.init()
    game_world.distance = play_mode.cfg['boss_at']
    play_mode.events.clear()
    step(150)
    shot('ui_final_boss')
    game_world.boss.hp = 0.5
    step(300)
    at(result_mode, '최종 보스 처치')
    step(60)
    key(K.SDLK_RETURN)
    at(ending_mode, '엔딩 화면')
    step(140)
    shot('ui_ending')
    key(K.SDLK_RETURN)
    at(title_mode, '엔딩 → 타이틀')
    assert save_data.data['cleared_stage'] == config.LAST_STAGE
    shot('ui_title_after')

    # 저장 파일이 깨져 있어도 실행
    with open(save_data.PATH, 'w') as f:
        f.write('{"coins": "abc", "start_level": 99')
    save_data.load()
    assert save_data.data == save_data.DEFAULT
    with open(save_data.PATH, 'w') as f:
        f.write('{"coins": "abc", "start_level": 99, "best_soldiers": 7}')
    save_data.load()
    assert save_data.data['coins'] == 0 and save_data.data['start_level'] == 5
    assert save_data.data['best_soldiers'] == 7
    print('  ok 손상된 저장 파일 처리')
    # 데모 모드: 전체 해금 + 저장 파일 불변
    before = open(save_data.PATH).read()
    save_data.demo = True
    game_framework.change_mode(title_mode)
    assert all(save_data.stage_unlocked(n) for n in range(1, config.LAST_STAGE + 1))
    assert save_data.level('fire') == save_data.DEMO_LEVEL
    save_data.try_upgrade('fire')
    game_framework.change_mode(title_mode)
    assert save_data.level('fire') == save_data.DEMO_LEVEL + 1, '데모 진행은 실행 중에는 유지'
    assert open(save_data.PATH).read() == before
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
