"""게임 전역 설정값."""
import os

TITLE = 'WAR BUSTERS'
W, H = 1080, 800                 # 창 크기 (탄막을 피할 수 있게 가로를 넓게)
CENTER_X = W // 2
BRIDGE_L, BRIDGE_R = 140, 940    # 다리 상판의 좌우 경계
SQUAD_Y = 150                    # 병사 무리의 화면 y 위치 (고정, 다리가 스크롤됨)
UI_X = (W - 540) // 2            # 폭 540 기준으로 배치한 메뉴를 가운데로 옮기는 값
LAST_STAGE = 6
BASE = os.path.dirname(os.path.abspath(__file__))


def asset(name):
    return os.path.join(BASE, 'assets', name)


def sound_path(name):
    return os.path.join(BASE, 'assets', 'sound', name)


def data_path(name):
    return os.path.join(BASE, 'data', name)
