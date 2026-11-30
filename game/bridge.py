"""다리 배경: 세로로 이어 붙인 타일을 카메라 거리만큼 스크롤. (낮 / 노을 / 밤)"""
import assets
import camera
import config
import game_world
from bridge_tiles import THEMES, TILE_H


def draw_scrolling(theme, distance, height=config.H):
    """바닥부터 height 높이까지 타일을 채운다."""
    image = assets.image(THEMES[theme])
    y = -(distance % TILE_H)
    while y < height:
        image.draw(config.W / 2, y + TILE_H / 2)
        y += TILE_H


class Bridge:
    def __init__(self, theme='day'):
        self.theme = theme

    def update(self):
        pass

    def draw(self):
        draw_scrolling(self.theme, game_world.distance, camera.view_h())
