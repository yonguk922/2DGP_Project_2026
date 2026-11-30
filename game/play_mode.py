"""플레이 화면: 스테이지 데이터에 따라 게이트·적·보급 상자·보스를 생성하고 한 판을 진행한다."""
from pico2d import (clear_canvas, update_canvas, get_events,
                    SDL_QUIT, SDL_KEYDOWN, SDL_KEYUP, SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP,
                    SDLK_ESCAPE, SDLK_r, SDLK_m, SDLK_p, SDLK_LEFT, SDLK_RIGHT, SDLK_a, SDLK_d)

import camera
import config
import fx
import game_framework
import game_world
import result_mode
import save_data
import sound
import stage_data
import title_mode
import ui
from boss import Boss
from bridge import Bridge
from crate import SupplyCrate
from enemy import KINDS, add_enemy
from gate import Gate
from hud import Hud
from squad import Squad

stage_no = 1
squad = None
boss = None
cfg = None
events = []
event_i = 0
keys = set()
dragging = False
drag_x = 0                  # 드래그 중인 마우스의 화면 x
paused = False
pause_menu = None
boss_spawned = False
boss_arrival_sent = False
boss_dead_sent = False

GATE_LEFT_X, GATE_RIGHT_X = config.CENTER_X - 200, config.CENTER_X + 200
CLEAR_BONUS = 50            # 클리어 보너스 = 50 × 스테이지 + 남은 병사 10명당 1코인
SURVIVOR_BONUS_MAX = 300


def init():
    global squad, boss, cfg, events, event_i, keys, dragging, paused
    global boss_spawned, boss_arrival_sent, boss_dead_sent
    game_world.reset()
    cfg = stage_data.load(stage_no)
    events = sorted(cfg['events'], key=lambda e: e['at'])
    event_i = 0
    keys = set()
    dragging = False
    paused = False
    boss = None
    boss_spawned = boss_arrival_sent = boss_dead_sent = False

    camera.reset(cfg.get('theme', 'day'))
    game_world.add_object(Bridge(cfg.get('theme', 'day')), 0)
    squad = Squad(save_data.start_soldiers())
    game_world.player = squad
    game_world.add_object(squad, 2)
    game_world.add_object(Hud(stage_no, cfg['boss_at']), 4)
    game_world.add_collision_pair('squad:enemy', squad, None)
    game_world.add_collision_pair('squad:ebullet', squad, None)
    game_world.scroll_speed = cfg['speed']
    fx.banner('t_intro_%d.png' % stage_no, 560, 2.4)
    sound.music('bgm_run')


def finish():
    pass          # 마지막 장면은 결과 화면 배경으로 쓰기 위해 월드를 그대로 둔다


# ---------------------------------------------------------------- 입력
def set_paused(value):
    global paused, pause_menu, dragging
    paused = value
    keys.clear()                      # 일시정지 중에 뗀 키가 눌린 채로 남지 않게
    dragging = False
    squad.target_x = None
    squad.dir = 0
    if paused:
        pause_menu = ui.Menu([ui.Button('resume', config.W / 2, 350, label='t_resume.png'),
                              ui.Button('retry', config.W / 2, 280, label='t_restart.png'),
                              ui.Button('title', config.W / 2, 210, label='t_totitle.png')])
        sound.pause_music()
    else:
        sound.resume_music()


def handle_events():
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_KEYDOWN and e.key == SDLK_m:
            sound.toggle_mute()
        elif paused:
            if handle_pause(e):
                return                # 다른 화면으로 넘어갔으면 남은 입력은 버린다
        elif e.type == SDL_KEYDOWN:
            if e.key in (SDLK_ESCAPE, SDLK_p):
                set_paused(True)
            elif e.key in (SDLK_LEFT, SDLK_a, SDLK_RIGHT, SDLK_d):
                keys.add(e.key)
                squad.target_x = None
        elif e.type == SDL_KEYUP:
            keys.discard(e.key)
        elif e.type == SDL_MOUSEBUTTONDOWN:
            start_drag(e.x)
        elif e.type == SDL_MOUSEMOTION and dragging:
            move_drag(e.x)
        elif e.type == SDL_MOUSEBUTTONUP:
            stop_drag()
    if not paused:
        if dragging:
            squad.target_x = camera.to_world_x(drag_x)    # 줌이 바뀌어도 마우스 아래로
        left = bool(keys & {SDLK_LEFT, SDLK_a})
        right = bool(keys & {SDLK_RIGHT, SDLK_d})
        squad.dir = int(right) - int(left)


def start_drag(x):
    global dragging
    dragging = True
    move_drag(x)


def move_drag(x):
    global drag_x
    drag_x = x
    squad.target_x = camera.to_world_x(x)


def stop_drag():
    global dragging
    dragging = False
    squad.target_x = None


def handle_pause(e):
    """일시정지 메뉴 입력. 화면이 바뀌면 True."""
    if e.type == SDL_KEYDOWN and e.key in (SDLK_r, SDLK_p):
        set_paused(False)
        return False
    if e.type == SDL_KEYDOWN and e.key == SDLK_ESCAPE:
        game_framework.change_mode(title_mode)
        return True
    choice = pause_menu.handle(e)
    if choice == 'resume':
        set_paused(False)
    elif choice == 'retry':
        set_paused(False)
        init()
        return True
    elif choice == 'title':
        game_framework.change_mode(title_mode)
        return True
    return False


# ---------------------------------------------------------------- 생성
def spawn_events():
    global event_i
    while event_i < len(events) and events[event_i]['at'] <= game_world.distance:
        spawn(events[event_i])
        event_i += 1


def spawn(ev):
    y = camera.view_h() + 60
    t = ev['type']
    hp_scale = enemy_hp_scale()
    if t == 'gates':
        gl = Gate(GATE_LEFT_X, y, ev['left']['op'], ev['left']['value'])
        gr = Gate(GATE_RIGHT_X, y, ev['right']['op'], ev['right']['value'])
        gl.partner, gr.partner = gr, gl
        for g in (gl, gr):
            game_world.add_object(g, 1)
            game_world.add_collision_pair('bullet:gate', None, g)
    elif t == 'crate':
        c = SupplyCrate(ev['x'], y, ev['bonus'], ev['hp'])
        game_world.add_object(c, 1)
        game_world.add_collision_pair('bullet:crate', None, c)
    elif t == 'grunts':
        count, cx = ev['count'], ev['x']
        per_row = 8
        for i in range(count):
            row, col = divmod(i, per_row)
            n_in_row = min(per_row, count - row * per_row)
            x = cx + (col - (n_in_row - 1) / 2) * 36
            add_enemy(KINDS['grunt'](x, y + row * 30, hp_scale))
    elif t in KINDS:
        add_enemy(KINDS[t](ev['x'], y, hp_scale))
    else:
        raise ValueError('알 수 없는 스테이지 이벤트: %s' % t)


def enemy_hp_scale():
    """적 체력 배율: 부대가 커지는 만큼 스테이지 뒤쪽으로 갈수록 단단해진다."""
    progress = min(1.0, game_world.distance / cfg['boss_at'])
    return cfg.get('enemy_hp', 1.0) * (1.0 + cfg.get('hp_ramp', 0.0) * progress)


def boss_hp():
    """보스 체력: 스테이지의 최소 체력과, 등장할 때의 병사 수에 비례한 값 중 큰 쪽.
    (부대를 아무리 크게 불려도 보스전이 순식간에 끝나지 않게)"""
    info = cfg['boss']
    return max(info['hp'], squad.n * info.get('hp_per_soldier', 0))


def spawn_boss():
    global boss
    boss = Boss(dict(cfg['boss'], hp=boss_hp(), summon_hp=enemy_hp_scale()))
    game_world.boss = boss
    game_world.add_object(boss, 3)
    game_world.add_collision_pair('bullet:boss', None, boss)
    fx.banner('t_boss_final.png' if boss.final else 't_boss.png', 400)
    sound.music('bgm_boss')
    sound.play('warning')


# ---------------------------------------------------------------- 갱신
def update():
    global boss_spawned, boss_arrival_sent, boss_dead_sent
    if paused:
        return
    dt = game_framework.frame_time
    camera.update(dt)
    game_world.distance += game_world.scroll_speed * dt
    spawn_events()

    if not boss_spawned and game_world.distance >= cfg['boss_at']:
        boss_spawned = True
        spawn_boss()

    game_world.update()
    game_world.handle_collisions()

    if boss and boss.arrived() and not boss_arrival_sent:
        boss_arrival_sent = True
        game_world.scroll_speed = 0.0                      # 보스전: 스크롤 정지
        squad.sm.add_event(('BOSS_ARRIVED', 0))
    if boss and boss.is_dying() and not boss_dead_sent and not squad.is_dead():
        boss_dead_sent = True
        squad.sm.add_event(('BOSS_DEAD', 0))
        clear_leftovers()
        sound.music(None)
        sound.play('clear')

    if squad.dead_finished():
        end_stage(False)
    elif squad.win_finished():
        end_stage(True)


def clear_leftovers():
    """보스를 쓰러뜨리면 남은 졸개와 적 탄은 사라진다."""
    for o in list(game_world.objects_in(1)):
        if getattr(o, 'is_enemy', False):
            fx.pop(o.x, o.y, 'white', 60)
            game_world.remove_object(o)
    for o in list(game_world.objects_in(2)):
        if o.__class__.__name__ == 'EnemyBullet':
            game_world.remove_object(o)


def end_stage(cleared):
    coins = game_world.stats['coins']
    if cleared:
        coins += CLEAR_BONUS * stage_no + min(squad.n // 10, SURVIVOR_BONUS_MAX)
    result_mode.setup('clear' if cleared else 'gameover', stage_no, squad.n, coins,
                      squad.peak, game_world.stats['kills'])
    game_framework.change_mode(result_mode)


def draw():
    clear_canvas()
    camera.render_scene()
    if paused:
        ui.draw_img('px_black.png', config.W / 2, config.H / 2, config.W, config.H, alpha=0.65)
        ui.draw_img('t_pause.png', config.W / 2, 470)
        pause_menu.draw()
        ui.draw_img('t_pause_help.png', config.W / 2, 36)
    update_canvas()
