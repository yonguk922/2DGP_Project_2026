"""무기 단계: 권총 → 기관총 → 전차포.  (2차 발표에서 추가한 '무기 진화')

interval   : 발사 간격(초)          per        : 병사 몇 명마다 탄 1발이 늘어나는지
max_shots  : 한 번에 나가는 탄 상한   damage     : 탄 1발의 기본 피해
gate_power : 게이트·무기 상자에 맞았을 때 몇 발로 치는지
splash     : 폭발 반경(0이면 폭발 없음)
"""
PISTOL, MACHINE_GUN, CANNON = 1, 2, 3

WEAPONS = {
    PISTOL: {'interval': 0.30, 'per': 8, 'max_shots': 12, 'damage': 1.0, 'speed': 720,
             'gate_power': 1, 'splash': 0, 'sheet': 'soldier.png', 'bullet': 'bullet.png',
             'sound': 'shot_pistol', 'name_img': 't_w_pistol.png'},
    MACHINE_GUN: {'interval': 0.18, 'per': 8, 'max_shots': 12, 'damage': 1.0, 'speed': 900,
                  'gate_power': 1, 'splash': 0, 'sheet': 'soldier_mg.png', 'bullet': 'bullet_mg.png',
                  'sound': 'shot_mg', 'name_img': 't_w_mg.png'},
    CANNON: {'interval': 0.48, 'per': 10, 'max_shots': 7, 'damage': 6.0, 'speed': 640,
             'gate_power': 3, 'splash': 60, 'sheet': 'soldier_cannon.png', 'bullet': 'shell.png',
             'sound': 'shot_cannon', 'name_img': 't_w_cannon.png'},
}
SPLASH_RATIO = 0.6          # 폭발에 휘말린 주변 적이 받는 피해 비율
MAX_POWER = 6.0             # 탄 상한을 넘는 병사는 탄 위력으로 합쳐진다 (이 배수까지)


def volley(tier, soldiers):
    """(이번에 나갈 탄 수, 탄 1발의 위력 배수). 병사 수가 곧 화력."""
    w = WEAPONS[tier]
    want = 1 + soldiers // w['per']
    shots = min(want, w['max_shots'], max(1, soldiers))
    power = min(MAX_POWER, max(1.0, want / shots)) if want > w['max_shots'] else 1.0
    return shots, power
