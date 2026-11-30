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
import weapons
from squad import OFFSETS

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
        fx.pop(random.randint(40, config.W - 40), random.randint(430, 770),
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
    tiers = (weapons.PISTOL, weapons.MACHINE_GUN, weapons.CANNON)
    for i, (ox, oy) in enumerate(OFFSETS[:45]):
        sheet = assets.image(weapons.WEAPONS[tiers[i % 3]]['sheet'])
        bounce = 6 * abs(math.sin(t * 6 + i))
        sheet.clip_draw((f + i) % 4 * 40, 0, 40, 40, W / 2 + ox * 2.0, 380 + oy * 1.6 + bounce, 36, 36)
    ui.draw_img('px_black.png', W / 2, 180, 420, 120, alpha=0.6)
    ui.draw_img('t_label_best.png', 190, 205)
    ui.text(str(save_data.data['best_soldiers']), 350, 205, 36, 'yellow', align='left')
    ui.draw_img('t_label_cleared.png', 190, 155)
    ui.text('%d/%d' % (save_data.data['cleared_stage'], config.LAST_STAGE), 350, 155, 36, 'white', align='left')
    if t >= INPUT_DELAY:
        ui.draw_img('t_press_enter.png', W / 2, 70, alpha=0.6 + 0.4 * math.sin(t * 4))
    update_canvas()
