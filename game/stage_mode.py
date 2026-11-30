"""스테이지 선택 화면. 클리어한 다음 스테이지까지 열린다."""
from pico2d import (clear_canvas, update_canvas, get_events,
                    SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE, SDLK_m)

import bridge
import config
import game_framework
import game_world
import save_data
import sound
import stage_data
import ui

menu = None
themes = {}


def init():
    global menu, themes
    game_world.reset()
    buttons = []
    for n in range(1, config.LAST_STAGE + 1):
        row, col = divmod(n - 1, 2)
        buttons.append(ui.Button(n, config.UI_X + 160 + col * 220, 600 - row * 130, 180, 104,
                                 enabled=save_data.stage_unlocked(n)))
    buttons.append(ui.Button('back', config.W / 2, 100, 220, 52, label='t_back.png'))
    themes = {n: stage_data.load(n).get('theme', 'day') for n in range(1, config.LAST_STAGE + 1)}
    menu = ui.Menu(buttons, selected=save_data.next_stage() - 1, columns=2)
    sound.music('bgm_title')


def finish():
    pass


def handle_events():
    import title_mode
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_KEYDOWN and e.key == SDLK_ESCAPE:
            game_framework.change_mode(title_mode)
            return
        elif e.type == SDL_KEYDOWN and e.key == SDLK_m:
            sound.toggle_mute()
        else:
            choice = menu.handle(e)
            if choice == 'back':
                game_framework.change_mode(title_mode)
                return
            if choice:
                import play_mode
                play_mode.stage_no = choice
                game_framework.change_mode(play_mode)
                return


def update():
    game_world.distance += 70 * game_framework.frame_time


def draw():
    W, H = config.W, config.H
    n = menu.selected().key
    clear_canvas()
    bridge.draw_scrolling(themes.get(n, 'day'), game_world.distance)
    ui.draw_img('px_black.png', W / 2, H / 2, W, H, alpha=0.62)
    ui.draw_img('t_h_select.png', W / 2, 720)
    menu.draw()
    for b in menu.buttons[:-1]:
        ui.text(str(b.key), b.x, b.y + 8, 52, 'white', alpha=1.0 if b.enabled else 0.3)
        if not b.enabled:
            ui.draw_img('t_locked.png', b.x, b.y - 30)
        elif b.key <= save_data.game_state().cleared_stage:
            ui.draw_img('t_cleared_mark.png', b.x, b.y - 30)
    if n != 'back':
        ui.draw_img('t_intro_%d.png' % n, W / 2, 205)
    update_canvas()
