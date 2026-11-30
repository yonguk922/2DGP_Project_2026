"""결과 화면: 스테이지 클리어 / 게임 오버."""
from pico2d import (clear_canvas, update_canvas, get_events,
                    SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE, SDLK_m)

import config
import game_framework
import game_world
import save_data
import sound
import ui

INPUT_DELAY = 0.6       # 플레이 중에 누르던 입력으로 바로 넘어가지 않도록 잠시 대기

kind = 'gameover'
stage = 1
remaining = 0
coins = 0
peak = 0
kills = 0
new_record = False
menu = None
t = 0.0


def setup(k, stage_no, remain, earned, peak_soldiers, kill_count):
    """저장 데이터를 갱신하고 표시할 값을 정해 둔다."""
    global kind, stage, remaining, coins, peak, kills, new_record
    kind, stage, remaining, coins = k, stage_no, remain, earned
    peak, kills = peak_soldiers, kill_count
    new_record = save_data.record_result(stage_no, k == 'clear', peak_soldiers, earned)


def init():
    global menu, t
    t = 0.0
    cx = config.W / 2
    if kind != 'clear':
        buttons = [ui.Button('retry', cx, 230, label='t_retry.png'),
                   ui.Button('upgrade', cx, 160, label='t_menu_upgrade.png'),
                   ui.Button('title', cx, 90, label='t_totitle.png')]
        sound.music(None)
        sound.play('fail')
    elif stage < config.LAST_STAGE:
        buttons = [ui.Button('upgrade', cx, 230, label='t_up_and_next.png'),
                   ui.Button('next', cx, 160, label='t_next.png'),
                   ui.Button('title', cx, 90, label='t_totitle.png')]
    else:
        buttons = [ui.Button('ending', cx, 180, label='t_ending.png')]
    menu = ui.Menu(buttons)


def finish():
    pass


def run_choice(choice):
    import play_mode
    if choice in ('retry', 'next'):
        play_mode.stage_no = stage if choice == 'retry' else stage + 1
        game_framework.change_mode(play_mode)
    elif choice == 'upgrade':
        import upgrade_mode
        if kind == 'clear':
            upgrade_mode.setup(stage + 1)
        else:
            upgrade_mode.setup(stage, retry=True)
        game_framework.change_mode(upgrade_mode)
    elif choice == 'ending':
        import ending_mode
        game_framework.change_mode(ending_mode)
    else:
        import title_mode
        game_framework.change_mode(title_mode)


def handle_events():
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_KEYDOWN and e.key == SDLK_m:
            sound.toggle_mute()
        elif t < INPUT_DELAY:
            continue
        elif e.type == SDL_KEYDOWN and e.key == SDLK_ESCAPE:
            run_choice('title')
            return
        else:
            choice = menu.handle(e)
            if choice:
                run_choice(choice)
                return


def update():
    global t
    t += game_framework.frame_time


def draw():
    W, H = config.W, config.H
    clear_canvas()
    game_world.render()                       # 마지막 장면을 배경으로 남겨 둔다
    ui.draw_img('px_black.png', W / 2, H / 2, W, H, alpha=0.72)
    if kind == 'clear':
        ui.draw_img('t_allclear.png' if stage >= config.LAST_STAGE else 't_clear.png', W / 2, 660)
    else:
        ui.draw_img('t_gameover.png', W / 2, 660)
    rows = (('t_label_soldier.png', str(remaining), 'white'),
            ('t_label_peak.png', str(peak), 'white'),
            ('t_label_kills.png', str(kills), 'white'),
            ('t_label_coin.png', '+%d' % coins, 'yellow'),
            ('t_label_best.png', str(save_data.game_state().best_soldiers), 'white'))
    for i, (label, value, color) in enumerate(rows):
        y = 565 - i * 50
        ui.draw_img(label, config.UI_X + 180, y)
        ui.text(value, config.UI_X + 350, y, 36, color, align='left')
        if label == 't_label_coin.png':
            ui.draw_img('coin.png', config.UI_X + 322, y)
    if new_record:
        ui.draw_img('t_new_record.png', W / 2, 305)
    if t >= INPUT_DELAY:
        menu.draw()
    update_canvas()
