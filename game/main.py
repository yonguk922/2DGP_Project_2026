"""WAR BUSTERS 진입점:  python main.py          (일반 실행)
          python main.py --demo   (발표용: 전체 스테이지 선택 + 업그레이드 3레벨, 저장 안 함)"""
import sys

from pico2d import open_canvas, close_canvas, hide_lattice
import pico2d.pico2d as pico_core
from sdl2 import SDL_SetWindowTitle

import config
import game_framework
import save_data
import sound
import title_mode

save_data.demo = '--demo' in sys.argv[1:]
open_canvas(config.W, config.H)
hide_lattice()
SDL_SetWindowTitle(pico_core.window, config.TITLE.encode('utf-8'))
save_data.load()
sound.init()
game_framework.run(title_mode)
sound.shutdown()
close_canvas()
