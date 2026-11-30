"""타이틀 화면: 게임 시작 / 스테이지 선택 / 업그레이드 / 종료."""

from pico2d import (clear_canvas, update_canvas, get_events,
                    SDL_QUIT, SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDLK_ESCAPE, SDLK_r, SDLK_m)

import assets
import bridge
import config
import game_framework
import game_world
import save_data
import sound
import ui

t = 0.0
menu = None
confirm_t = 0.0                 # 초기화 확인 대기 시간 (두 번 눌러야 초기화)
done_t = 0.0
RESET_BUTTON = ui.Button('reset', config.W / 2, 58, 250, 30)


def init():
    global t, menu, confirm_t, done_t
    t = confirm_t = done_t = 0.0
    save_data.load()
    game_world.reset()
    menu = ui.Menu([ui.Button('start', config.W / 2, 350, label='t_start.png'),
                    ui.Button('select', config.W / 2, 285, label='t_menu_select.png'),
                    ui.Button('upgrade', config.W / 2, 220, label='t_menu_upgrade.png'),
                    ui.Button('quit', config.W / 2, 155, label='t_menu_quit.png')])
    sound.music('bgm_title')


def finish():
    pass


def request_reset():
    """첫 번째는 확인 문구, 3초 안에 한 번 더 누르면 초기화."""
    global confirm_t, done_t
    if confirm_t > 0:
        save_data.reset()
        confirm_t = 0.0
        done_t = 2.0
        sound.play('upgrade')
    else:
        confirm_t = 3.0
        sound.play('deny')


def run_choice(choice):
    if choice == 'start':
        import play_mode
        play_mode.stage_no = save_data.next_stage()
        game_framework.change_mode(play_mode)
    elif choice == 'select':
        import stage_mode
        game_framework.change_mode(stage_mode)
    elif choice == 'upgrade':
        import upgrade_mode
        upgrade_mode.setup(None)
        game_framework.change_mode(upgrade_mode)
    elif choice == 'quit':
        game_framework.quit()


def handle_events():
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_KEYDOWN and e.key == SDLK_ESCAPE:
            game_framework.quit()
        elif e.type == SDL_KEYDOWN and e.key == SDLK_r:
            request_reset()
        elif e.type == SDL_KEYDOWN and e.key == SDLK_m:
            sound.toggle_mute()
        elif e.type == SDL_MOUSEBUTTONDOWN and RESET_BUTTON.contains(*ui.mouse_pos(e)):
            request_reset()
        else:
            choice = menu.handle(e)
            if choice:
                run_choice(choice)
                return


def update():
    global t, confirm_t, done_t
    dt = game_framework.frame_time
    t += dt
    confirm_t = max(0.0, confirm_t - dt)
    done_t = max(0.0, done_t - dt)
    game_world.distance += 70 * dt


def draw():
    W, H = config.W, config.H
    clear_canvas()
    bridge.draw_scrolling('day', game_world.distance)
    ui.draw_img('px_black.png', W / 2, H / 2, W, H, alpha=0.6)

    ui.draw_img('t_title.png', W / 2, 710)
    ui.draw_img('t_sub.png', W / 2, 615)

    # 합체 안내: 일반 병사 → 기관총병 → 로봇
    f = int(t * 9) % 4
    squad = assets.image('soldier.png')
    for k, (dx, dy) in enumerate(((0, 22), (-26, -4), (26, -4), (0, -28))):
        squad.clip_draw(((f + k) % 4) * 40, 0, 40, 40, W / 2 - 220 + dx, 515 + dy, 38, 38)
    assets.image('soldier_mg.png').clip_draw(f * 40, 0, 40, 40, W / 2, 515, 64, 64)
    assets.image('robot.png').clip_draw(f * 96, 0, 96, 96, W / 2 + 220, 515, 104, 104)
    for dx in (-110, 110):
        ui.draw_img('arrow.png', W / 2 + dx, 515)
    ui.draw_img('t_merge_help.png', W / 2, 450)
    ui.draw_img('t_next_stage.png', W / 2 - 26, 405)
    ui.text(str(save_data.next_stage()), W / 2 + 74, 405, 28, 'yellow')

    menu.draw()

    d = save_data.game_state()
    ox = config.UI_X
    ui.draw_img('t_label_coins_have.png', ox + 62, 102)
    ui.draw_img('coin.png', ox + 118, 102)
    ui.text(str(d.coins), ox + 134, 102, 22, 'yellow', align='left')
    ui.draw_img('t_label_best.png', ox + 270, 102)
    ui.text(str(d.best_soldiers), ox + 322, 102, 22, 'white', align='left')
    ui.draw_img('t_label_cleared.png', ox + 452, 102)
    ui.text('%d/%d' % (d.cleared_stage, config.LAST_STAGE), ox + 492, 102, 22, 'white', align='left')

    if done_t > 0:
        ui.draw_img('t_reset_done.png', W / 2, 58)
    elif confirm_t > 0:
        ui.draw_img('t_reset_confirm.png', W / 2, 58)
    else:
        ui.draw_img('t_reset.png', W / 2, 58)
    ui.draw_img('t_help.png', W / 2, 24)
    if d.muted:
        ui.draw_img('t_muted.png', W - 46, H - 20)
    update_canvas()
