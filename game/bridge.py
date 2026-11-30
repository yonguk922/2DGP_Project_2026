"""다리 배경: 세로로 이어 붙인 타일을 카메라 거리만큼 스크롤. (낮 / 노을 / 밤)"""
import assets
import config
import game_world

THEMES = {'day': 'bridge.png', 'sunset': 'bridge_sunset.png', 'night': 'bridge_night.png'}
TILE_H = 900


def draw_scrolling(theme, distance):
    image = assets.image(THEMES[theme])
    off = distance % TILE_H
    image.draw(config.W / 2, TILE_H / 2 - off)
    image.draw(config.W / 2, TILE_H / 2 - off + TILE_H)


class Bridge:
    def __init__(self, theme='day'):
        self.theme = theme

    def update(self):
        pass

    def draw(self):
        draw_scrolling(self.theme, game_world.distance)
