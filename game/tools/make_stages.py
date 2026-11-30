"""스테이지 데이터(data/stage_N.json) 생성기.  게이트·적·무기 상자 배치를 여기서 설계한다.
at = 다리를 달린 누적 거리(px).  수치는 플레이 테스트하며 조정한다.
마지막 이벤트는 보스 등장(boss_at)보다 700 이상 앞에 둔다 (보스전 전에 모두 지나가도록)."""
import json
import os

OUT = os.path.join(os.path.dirname(__file__), '..', 'data')


def add(v):
    return {'op': 'add', 'value': v}


def mul(v):
    return {'op': 'mul', 'value': v}


def div(v):
    return {'op': 'div', 'value': v}


def gates(at, l, r):
    return {'at': at, 'type': 'gates', 'left': l, 'right': r}


def grunts(at, x, count):
    return {'at': at, 'type': 'grunts', 'x': x, 'count': count}


def crate(at, tier, hp, x=270):
    return {'at': at, 'type': 'crate', 'x': x, 'tier': tier, 'hp': hp}


def one(kind, at, x):
    return {'at': at, 'type': kind, 'x': x}


def charger(at, x):
    return one('charger', at, x)


def shooter(at, side):
    return one('shooter', at, 125 if side == 'L' else 415)


def shield(at, x):
    return one('shield', at, x)


def bomber(at, x):
    return one('bomber', at, x)


def splitter(at, x):
    return one('splitter', at, x)


MG, CANNON = 2, 3

STAGES = {
    1: {  # 튜토리얼 · 쉬운 선택 (+, × 위주, 일반 무리, 중간 보스 패턴 1개)
        'theme': 'day', 'speed': 200, 'weapon': 1, 'enemy_hp': 1.0, 'boss_at': 9400,
        'events': [
            gates(500, add(10), add(-8)),
            grunts(1300, 270, 6),
            gates(2000, mul(2), add(5)),
            grunts(2700, 190, 4), grunts(2700, 350, 4),
            gates(3500, add(15), div(2)),
            grunts(4300, 270, 8),
            crate(5100, MG, 20, 200),
            grunts(5900, 330, 8),
            gates(6600, add(20), add(-6)),
            grunts(7400, 200, 8), grunts(7500, 340, 8),
            gates(8300, add(12), add(-10)),
        ],
        'boss': {'sprite': 'boss.png', 'hp': 1100, 'patterns': ['slam'], 'cooldown': 1.6,
                 'slam_base': 8, 'slam_ratio': 0.10},
    },
    2: {  # 위험한 게이트(−, ÷) 증가, 돌진형, 강화된 중간 보스
        'theme': 'day', 'speed': 210, 'weapon': 1, 'enemy_hp': 1.0, 'boss_at': 10400,
        'events': [
            gates(500, add(-12), add(10)),
            grunts(1300, 270, 8),
            charger(1900, 200),
            gates(2500, div(2), add(12)),
            crate(3300, MG, 28, 340),
            grunts(4000, 190, 6), grunts(4000, 350, 6), charger(4300, 350),
            gates(5000, add(-20), mul(2)),
            charger(5700, 180), charger(5850, 360), grunts(6100, 270, 8),
            gates(6800, add(-15), add(18)),
            grunts(7600, 270, 12),
            gates(8300, div(2), add(18)),
            charger(9000, 270), grunts(9200, 270, 8),
        ],
        'boss': {'sprite': 'boss.png', 'hp': 2000, 'patterns': ['slam'], 'cooldown': 1.0,
                 'slam_base': 10, 'slam_ratio': 0.14},
    },
    3: {  # 원거리형, 연속 게이트, 쏴서 뒤집기, 전차포 등장
        'theme': 'sunset', 'speed': 220, 'weapon': 1, 'enemy_hp': 1.3, 'boss_at': 11200,
        'events': [
            gates(500, add(-10), add(10)),
            gates(900, add(12), add(-15)),
            crate(1700, MG, 22, 270),
            shooter(2400, 'L'), shooter(2600, 'R'), grunts(2800, 270, 8),
            gates(3600, div(2), add(-20)),
            charger(4300, 270), grunts(4500, 190, 6), grunts(4500, 350, 6),
            gates(5300, add(-18), mul(2)),
            shooter(6000, 'L'), shooter(6000, 'R'), charger(6400, 270),
            crate(7100, CANNON, 45, 200),
            gates(7900, add(15), div(2)),
            grunts(8600, 270, 16), charger(8800, 200), charger(8900, 340),
            gates(9600, add(-10), add(18)),
            shooter(10200, 'R'), grunts(10300, 220, 8),
        ],
        'boss': {'sprite': 'boss_green.png', 'hp': 4000, 'patterns': ['slam', 'fan'], 'cooldown': 1.2,
                 'slam_base': 10, 'slam_ratio': 0.14, 'fan_count': 7},
    },
    4: {  # 방패병: 단단한 적을 쏘면서 피하기
        'theme': 'sunset', 'speed': 220, 'weapon': 2, 'enemy_hp': 1.6, 'boss_at': 11800,
        'events': [
            gates(500, add(15), add(-8)),
            shield(1300, 180),
            grunts(1500, 340, 8),
            gates(2300, mul(2), add(20)),
            shield(3100, 360), shooter(3300, 'L'),
            gates(4100, add(-25), div(2)),
            charger(4800, 190), charger(4900, 350), grunts(5100, 270, 12),
            gates(5900, add(15), add(25)),
            crate(6700, CANNON, 55, 340),
            shield(7500, 180), shield(7650, 360), grunts(7900, 270, 12),
            gates(8700, div(2), add(-15)),
            shooter(9300, 'L'), shooter(9300, 'R'), shield(9500, 270),
            gates(10400, add(-20), add(25)),
            grunts(11000, 270, 12),
        ],
        'boss': {'sprite': 'boss_green.png', 'hp': 6000, 'patterns': ['slam', 'summon'], 'cooldown': 1.1,
                 'slam_base': 12, 'slam_ratio': 0.15, 'summon': ['grunt']},
    },
    5: {  # 폭탄병: 멀리서 터뜨려 연쇄 폭발
        'theme': 'night', 'speed': 230, 'weapon': 2, 'enemy_hp': 2.0, 'boss_at': 12400,
        'events': [
            gates(500, add(-15), add(15)),
            bomber(1300, 200), bomber(1400, 340),
            grunts(1700, 270, 12),
            gates(2500, mul(2), add(-20)),
            bomber(3200, 270), grunts(3250, 210, 4), grunts(3250, 330, 4),
            shooter(3600, 'L'), shooter(3700, 'R'),
            gates(4500, div(2), add(20)),
            shield(5200, 270), bomber(5500, 160), bomber(5500, 380),
            crate(6300, CANNON, 55, 200),
            gates(7100, add(-25), add(30)),
            charger(7800, 180), charger(7900, 270), charger(8000, 360), grunts(8300, 270, 16),
            gates(9100, add(25), div(2)),
            bomber(9800, 190), bomber(9850, 270), bomber(9900, 350), grunts(10000, 270, 8),
            gates(10700, add(-30), add(22)),
            shield(11400, 190), shooter(11500, 'R'),
        ],
        'boss': {'sprite': 'boss_blue.png', 'hp': 8000, 'patterns': ['fan', 'slam', 'summon'], 'cooldown': 1.1,
                 'slam_base': 12, 'slam_ratio': 0.15, 'fan_count': 8, 'summon': ['grunt', 'bomber', 'grunt']},
    },
    6: {  # 모든 요소 총동원 + 분열병, 최종 보스(패턴 3개)
        'theme': 'night', 'speed': 240, 'weapon': 2, 'enemy_hp': 2.4, 'boss_at': 13600,
        'events': [
            gates(500, add(-10), add(10)),
            gates(900, add(8), add(-15)),
            splitter(1700, 270), grunts(1900, 270, 8),
            gates(2700, div(2), add(-20)),
            shooter(3400, 'L'), shooter(3400, 'R'), splitter(3700, 190), charger(3900, 350),
            gates(4700, add(-18), mul(2)),
            shield(5400, 270), bomber(5700, 170), bomber(5700, 370),
            crate(6500, CANNON, 60, 270),
            gates(7300, div(2), div(2)),
            gates(7700, add(-10), add(16)),
            splitter(8400, 180), splitter(8500, 360), grunts(8800, 270, 16),
            shield(9500, 180), shield(9600, 360), shooter(9800, 'L'),
            gates(10500, add(20), add(-5)),
            charger(11100, 200), charger(11200, 340), bomber(11400, 270), splitter(11700, 270),
            gates(12500, add(30), add(-30)),
        ],
        'boss': {'sprite': 'boss_final.png', 'final': True, 'hp': 14000,
                 'patterns': ['slam', 'fan', 'summon'], 'cooldown': 1.0,
                 'slam_base': 12, 'slam_ratio': 0.16, 'fan_count': 9, 'summon': ['grunt', 'charger', 'grunt']},
    },
}

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for n, cfg in STAGES.items():
        cfg['events'].sort(key=lambda e: e['at'])
        assert cfg['events'][-1]['at'] <= cfg['boss_at'] - 700, n
        with open(os.path.join(OUT, 'stage_%d.json' % n), 'w', encoding='utf-8') as f:
            json.dump(dict(name='Stage %d' % n, **cfg), f, ensure_ascii=False, indent=1)
    print('stages written')
