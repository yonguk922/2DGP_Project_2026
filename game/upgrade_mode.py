"""업그레이드 화면: 시작 병사 수 / 발사 속도 / 총알 공격력 (각 최대 5레벨)."""
from pico2d import (clear_canvas, update_canvas, get_events,
                    SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE, SDLK_m, SDLK_1, SDLK_2, SDLK_3)

import bridge
import config
import game_framework
import game_world
import save_data
import sound
import ui

menu = None
next_stage = None           # 결과 화면에서 들어왔다면 이어서 갈 스테이지
retrying = False            # 게임 오버 뒤라면 True (같은 스테이지 재도전)
CARD_Y = {'start': 545, 'fire': 405, 'power': 265}


def setup(stage_to_continue, retry=False):
    global next_stage, retrying
    next_stage = stage_to_continue
    retrying = retry


def init():
    global menu
    game_world.reset()
    buttons = [ui.Button(k, config.W / 2, CARD_Y[k], 480, 124) for k in save_data.UPGRADES]
    if next_stage:
        buttons.append(ui.Button('next', config.W / 2, 140, label='t_retry.png' if retrying else 't_go_next.png'))
        buttons.append(ui.Button('title', config.W / 2, 74, label='t_totitle.png'))
        selected = 0 if any(can_buy(k) for k in save_data.UPGRADES) else 3
    else:
        buttons.append(ui.Button('title', config.W / 2, 110, label='t_totitle.png'))
        selected = 0
    menu = ui.Menu(buttons, selected)
    sound.music('bgm_title')


def finish():
    pass


def can_buy(key):
    return save_data.level(key) < save_data.MAX_LEVEL and save_data.game_state().coins >= save_data.upgrade_cost(key)


def buy(key):
    sound.play('upgrade' if save_data.try_upgrade(key) else 'deny')


def run_choice(choice):
    """화면이 바뀌면 True."""
    if choice in save_data.UPGRADES:
        buy(choice)
        return False
    if choice == 'next':
        import play_mode
        play_mode.stage_no = next_stage
        game_framework.change_mode(play_mode)
    else:
        import title_mode
        game_framework.change_mode(title_mode)
    return True


def handle_events():
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_KEYDOWN and e.key == SDLK_ESCAPE:
            run_choice('title')
            return
        elif e.type == SDL_KEYDOWN and e.key == SDLK_m:
            sound.toggle_mute()
        elif e.type == SDL_KEYDOWN and e.key in (SDLK_1, SDLK_2, SDLK_3):
            buy({SDLK_1: 'start', SDLK_2: 'fire', SDLK_3: 'power'}[e.key])
        else:
            choice = menu.handle(e)
            if choice and run_choice(choice):
                return


def update():
    game_world.distance += 70 * game_framework.frame_time


def value_text(key):
    """현재 효과를 숫자로: 시작 병사 수 / 발사 속도 % / 공격력 %."""
    if key == 'start':
        return str(save_data.start_soldiers())
    mult = save_data.fire_rate() if key == 'fire' else save_data.damage_mult()
    return '%d%%' % round(mult * 100)


def draw():
    W, H = config.W, config.H
    clear_canvas()
    bridge.draw_scrolling('sunset', game_world.distance)
    ui.draw_img('px_black.png', W / 2, H / 2, W, H, alpha=0.65)
    ui.draw_img('t_h_upgrade.png', W / 2, 735)
    ui.draw_img('t_label_coins_have.png', config.UI_X + 205, 665)
    ui.draw_img('coin.png', config.UI_X + 268, 665)
    ui.text(str(save_data.game_state().coins), config.UI_X + 286, 665, 32, 'yellow', align='left')

    menu.draw()
    for key in save_data.UPGRADES:
        y = CARD_Y[key]
        ox = config.UI_X
        ui.draw_img('t_up_%s.png' % key, ox + 150, y + 28)
        ui.text(value_text(key), ox + 462, y + 28, 32, 'white', align='right')
        lv = save_data.level(key)
        for i in range(save_data.MAX_LEVEL):
            ui.draw_img('pip_on.png' if i < lv else 'pip_off.png', ox + 62 + i * 36, y - 24)
        if lv >= save_data.MAX_LEVEL:
            ui.draw_img('t_maxlv.png', ox + 420, y - 24)
        else:
            ui.draw_img('t_label_cost.png', ox + 340, y - 24)
            ui.draw_img('coin.png', ox + 386, y - 24)
            ui.text(str(save_data.upgrade_cost(key)), ox + 404, y - 24, 28,
                    'yellow' if can_buy(key) else 'red', align='left')
    ui.draw_img('t_up_help.png', W / 2, 26)
    update_canvas()
