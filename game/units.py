"""병사 합체: 일반 병사 50명 = 기관총병 1명, 기관총병 50명(=2500명) = 레이저 로봇 1대.

병사 수(n)는 상한 없이 하나의 숫자로 관리하고, 화면의 부대 구성은 n 에서 계산한다.
예) n = 2,660  →  로봇 1대 + 기관총병 3명 + 일반 병사 10명
"""
import math

NORMAL, MG, ROBOT = 'normal', 'mg', 'robot'
MG_VALUE = 50                    # 기관총병 1명이 나타내는 병사 수
ROBOT_VALUE = 50 * MG_VALUE      # 로봇 1대가 나타내는 병사 수 (2500)
ROBOT_SHOW_MAX = 5               # 화면에 그리는 로봇 상한 (넘는 로봇의 화력은 합쳐진다)

UNITS = {
    # sheet: 스프라이트, cell: 시트 한 칸 크기, size: 그리는 크기, spacing: 대형 간격
    NORMAL: {'sheet': 'soldier.png', 'cell': 40, 'size': 27, 'spacing': 10.0,
             'interval': 0.30, 'bullet': 'bullet.png', 'speed': 760, 'sound': 'shot_pistol'},
    MG:     {'sheet': 'soldier_mg.png', 'cell': 40, 'size': 38, 'spacing': 14.0,
             'interval': 0.12, 'bullet': 'bullet_mg.png', 'speed': 950, 'sound': 'shot_mg'},
    ROBOT:  {'sheet': 'robot.png', 'cell': 96, 'size': 86},
}
SOLDIERS_PER_SHOT = 5            # 일반 병사 5명마다 탄 1발
MG_DPS = 40.0                    # 기관총병 1명의 초당 피해
MG_MAX_SHOTS = 8                 # 한 번에 나가는 기관총탄 상한 (넘는 화력은 탄 위력으로)
ROBOT_DPS = 2000.0               # 로봇 1대의 초당 피해
LASER_ON, LASER_OFF = 0.7, 0.3   # 레이저: 켜진 시간 / 식히는 시간
LASER_TICK = 0.1
LASER_WIDTH = 34
LASER_GATE_POWER = 3             # 레이저가 게이트에 닿을 때 한 번에 올리는 값

# 로봇이 여러 대일 때의 자리 (무리 중심 기준)와 그 바깥 반지름
ROBOT_SLOTS = {
    0: [], 1: [(0, 6)], 2: [(-40, 6), (40, 6)], 3: [(0, 40), (-44, -24), (44, -24)],
    4: [(-44, 40), (44, 40), (-44, -30), (44, -30)],
    5: [(-50, 44), (50, 44), (-50, -40), (50, -40), (0, 4)],
}
ROBOT_RADIUS = {0: 0, 1: 52, 2: 74, 3: 84, 4: 94, 5: 102}
GOLDEN = 2.399963


def decompose(n):
    """병사 수 → {종류: 마릿수}."""
    n = max(0, int(n))
    return {ROBOT: n // ROBOT_VALUE, MG: (n % ROBOT_VALUE) // MG_VALUE, NORMAL: n % MG_VALUE}


def volley(kind, count):
    """총을 쏘는 병사들의 (이번에 나갈 탄 수, 탄 1발의 기본 피해)."""
    if count <= 0:
        return 0, 0.0
    if kind == NORMAL:
        return math.ceil(count / SOLDIERS_PER_SHOT), 1.0
    shots = min(count, MG_MAX_SHOTS)
    return shots, count * MG_DPS * UNITS[MG]['interval'] / shots


def formation(shown):
    """{종류: 그릴 마릿수} → ({종류: [자리...]}, 부대 반지름).

    로봇은 가운데, 그 둘레에 기관총병, 가장 바깥에 일반 병사 (해바라기 나선 배치).
    """
    robots = shown[ROBOT]
    slots = {ROBOT: ROBOT_SLOTS[robots], MG: [], NORMAL: []}
    area = ROBOT_RADIUS[robots] ** 2
    index = 0
    for kind in (MG, NORMAL):
        spacing = UNITS[kind]['spacing']
        for _ in range(shown[kind]):
            r = math.sqrt(area + spacing * spacing * 0.5)
            a = index * GOLDEN
            slots[kind].append((r * math.cos(a), r * math.sin(a) * 0.9))
            area += spacing * spacing
            index += 1
    return slots, math.sqrt(area) + 14
