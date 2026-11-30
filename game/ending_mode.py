"""엔딩 화면: 최종 보스를 쓰러뜨리면 보여 준다 → 타이틀로."""
import math
import random

from pico2d import (clear_canvas, update_canvas, get_events,
                    SDL_QUIT, SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDLK_ESCAPE, SDLK_m)

import assets
import bridge
import config
import fx
import game_framework
import game_world
import save_data
import sound
import ui
import units

INPUT_DELAY = 1.5
t = 0.0
spark_t = 0.0


def init():
    global t, spark_t
    t = spark_t = 0.0
    game_world.reset()
    sound.music('bgm_title')
    sound.play('clear')


def finish():
    game_world.clear()


def handle_events():
    import title_mode
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_KEYDOWN and e.key == SDLK_m:
            sound.toggle_mute()
        elif t >= INPUT_DELAY and (e.type == SDL_MOUSEBUTTONDOWN
                                   or e.type == SDL_KEYDOWN and e.key in ui.CONFIRM_KEYS + (SDLK_ESCAPE,)):
            game_framework.change_mode(title_mode)
            return


def update():
    global t, spark_t
    dt = game_framework.frame_time
    t += dt
    game_world.distance += 90 * dt
    spark_t -= dt
    if spark_t <= 0:                              # 불꽃놀이
        spark_t = 0.22
        fx.pop(random.randint(60, config.W - 60), random.randint(430, 770),
               random.choice(['red', 'blue', 'white']), random.randint(70, 150))
    game_world.update()


def draw():
    W, H = config.W, config.H
    clear_canvas()
    bridge.draw_scrolling('night', game_world.distance)
    ui.draw_img('px_black.png', W / 2, H / 2, W, H, alpha=0.35)
    game_world.render()
    ui.draw_img('t_allclear.png', W / 2, 700)
    ui.draw_img('t_ending_msg.png', W / 2, 600)
    f = int(t * 9)
    slots, _ = units.formation({units.ROBOT: 3, units.MG: 24, units.NORMAL: 40})
    parade = [(sy, sx, kind) for kind, group in slots.items() for sx, sy in group]
    for i, (sy, sx, kind) in enumerate(sorted(parade, reverse=True)):
        info = units.UNITS[kind]
        bounce = 6 * abs(math.sin(t * 6 + i))
        size = info['size'] * 1.15
        assets.image(info['sheet']).clip_draw((f + i) % 4 * info['cell'], 0, info['cell'], info['cell'],
                                              W / 2 + sx * 1.5, 385 + sy * 1.1 + bounce, size, size)
    ui.draw_img('px_black.png', W / 2, 180, 420, 120, alpha=0.6)
    ui.draw_img('t_label_best.png', config.UI_X + 190, 205)
    ui.text(str(save_data.game_state().best_soldiers), config.UI_X + 350, 205, 36, 'yellow', align='left')
    ui.draw_img('t_label_cleared.png', config.UI_X + 190, 155)
    ui.text('%d/%d' % (save_data.game_state().cleared_stage, config.LAST_STAGE), config.UI_X + 350, 155, 36, 'white', align='left')
    if t >= INPUT_DELAY:
        ui.draw_img('t_press_enter.png', W / 2, 70, alpha=0.6 + 0.4 * math.sin(t * 4))
    update_canvas()
