"""스테이지 데이터(data/stage_N.json) 생성기.  게이트·적·보급 상자 배치를 여기서 설계한다.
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


def crate(at, bonus, hp, x):
    return {'at': at, 'type': 'crate', 'x': x, 'bonus': bonus, 'hp': hp}


def one(kind, at, x):
    return {'at': at, 'type': kind, 'x': x}


def charger(at, x):
    return one('charger', at, x)


def shooter(at, side):
    return one('shooter', at, 190 if side == 'L' else 890)


def shield(at, x):
    return one('shield', at, x)


def bomber(at, x):
    return one('bomber', at, x)


def splitter(at, x):
    return one('splitter', at, x)


# 다리(x 140~940) 위의 자리: 왼쪽 → 오른쪽
FL, L, C, R, FR = 250, 360, 540, 720, 830

STAGES = {
    1: {  # 튜토리얼 · 쉬운 선택 (+, × 위주, 일반 무리, 중간 보스 패턴 1개)
        'theme': 'day', 'speed': 200, 'enemy_hp': 1.0, 'hp_ramp': 1.5, 'boss_at': 9400,
        'events': [
            gates(500, add(10), add(-8)),
            grunts(1300, C, 12),
            gates(2000, mul(2), add(5)),
            grunts(2700, L, 8), grunts(2700, R, 8),
            gates(3500, add(15), div(2)),
            grunts(4300, C, 16),
            crate(5100, 30, 20, L),
            grunts(5900, R, 16),
            gates(6600, add(20), add(-6)),
            grunts(7400, L, 16), grunts(7500, R, 16),
            gates(8300, add(12), add(-10)),
        ],
        'boss': {'sprite': 'boss_1.png', 'hp': 7000, 'hp_per_soldier': 16, 'patterns': ['slam'], 'cooldown': 1.6,
                 'slam_base': 8, 'slam_ratio': 0.10},
    },
    2: {  # 위험한 게이트(−, ÷) 증가, 돌진형, 강화된 중간 보스
        'theme': 'day', 'speed': 210, 'enemy_hp': 1.0, 'hp_ramp': 3.0, 'boss_at': 10400,
        'events': [
            gates(500, add(-12), add(10)),
            grunts(1300, C, 16),
            charger(1900, L),
            gates(2500, div(2), add(12)),
            crate(3300, 50, 30, R),
            grunts(4000, L, 12), grunts(4000, R, 12), charger(4300, R),
            gates(5000, add(-20), mul(2)),
            charger(5700, FL), charger(5850, FR), grunts(6100, C, 16),
            gates(6800, add(-15), add(18)),
            grunts(7600, C, 24),
            gates(8300, div(2), add(18)),
            charger(9000, C), grunts(9200, C, 16),
        ],
        'boss': {'sprite': 'boss_2.png', 'hp': 15000, 'hp_per_soldier': 18, 'patterns': ['slam'], 'cooldown': 1.0,
                 'slam_base': 10, 'slam_ratio': 0.14},
    },
    3: {  # 원거리형, 연속 게이트, 쏴서 뒤집기
        'theme': 'sunset', 'speed': 220, 'enemy_hp': 1.2, 'hp_ramp': 5.0, 'boss_at': 11200,
        'events': [
            gates(500, add(-10), add(10)),
            gates(900, add(12), add(-15)),
            crate(1700, 50, 35, C),
            shooter(2400, 'L'), shooter(2600, 'R'), grunts(2800, C, 16),
            gates(3600, div(2), add(-20)),
            charger(4300, C), grunts(4500, L, 12), grunts(4500, R, 12),
            gates(5300, add(-18), mul(2)),
            shooter(6000, 'L'), shooter(6000, 'R'), charger(6400, C),
            crate(7100, 100, 60, L),
            gates(7900, add(15), div(2)),
            grunts(8600, L, 24), grunts(8600, R, 24), charger(8800, L), charger(8900, R),
            gates(9600, add(-10), add(18)),
            shooter(10200, 'R'), grunts(10300, L, 16),
        ],
        'boss': {'sprite': 'boss_3.png', 'hp': 32000, 'hp_per_soldier': 20, 'patterns': ['slam', 'fan'], 'cooldown': 1.2,
                 'slam_base': 10, 'slam_ratio': 0.14, 'fan_count': 6},
    },
    4: {  # 방패병: 단단한 적을 쏘면서 피하기
        'theme': 'sunset', 'speed': 220, 'enemy_hp': 1.5, 'hp_ramp': 8.0, 'boss_at': 11800,
        'events': [
            gates(500, add(15), add(-8)),
            shield(1300, L),
            grunts(1500, R, 16),
            gates(2300, mul(2), add(20)),
            shield(3100, R), shooter(3300, 'L'),
            gates(4100, add(-25), div(2)),
            charger(4800, L), charger(4900, R), grunts(5100, C, 24),
            gates(5900, add(15), add(25)),
            crate(6700, 200, 80, R),
            shield(7500, L), shield(7650, R), grunts(7900, C, 24),
            gates(8700, div(2), add(-15)),
            shooter(9300, 'L'), shooter(9300, 'R'), shield(9500, C),
            gates(10400, add(-20), mul(2)),
            grunts(11000, L, 16), grunts(11000, R, 16),
        ],
        'boss': {'sprite': 'boss_4.png', 'hp': 90000, 'hp_per_soldier': 22, 'patterns': ['slam', 'summon'], 'cooldown': 1.1,
                 'slam_base': 12, 'slam_ratio': 0.15, 'summon': ['grunt']},
    },
    5: {  # 폭탄병: 멀리서 터뜨려 연쇄 폭발
        'theme': 'night', 'speed': 230, 'enemy_hp': 1.5, 'hp_ramp': 14.0, 'boss_at': 12400,
        'events': [
            gates(500, add(-15), add(15)),
            bomber(1300, L), bomber(1400, R),
            grunts(1700, C, 24),
            gates(2500, mul(2), add(-20)),
            bomber(3200, C), grunts(3250, L, 8), grunts(3250, R, 8),
            shooter(3600, 'L'), shooter(3700, 'R'),
            gates(4500, div(2), add(20)),
            shield(5200, C), bomber(5500, FL), bomber(5500, FR),
            crate(6300, 300, 100, L),
            gates(7100, add(-25), add(30)),
            charger(7800, FL), charger(7900, C), charger(8000, FR), grunts(8300, L, 16), grunts(8300, R, 16),
            gates(9100, add(25), div(2)),
            bomber(9800, L), bomber(9850, C), bomber(9900, R), grunts(10000, C, 16),
            gates(10700, add(-30), mul(2)),
            shield(11400, L), shooter(11500, 'R'),
        ],
        'boss': {'sprite': 'boss_5.png', 'hp': 160000, 'hp_per_soldier': 22, 'patterns': ['fan', 'slam', 'summon'], 'cooldown': 1.1,
                 'slam_base': 12, 'slam_ratio': 0.15, 'fan_count': 7, 'summon': ['grunt', 'bomber', 'grunt']},
    },
    6: {  # 모든 요소 총동원 + 분열병, 최종 보스(악마, 2페이즈)
        'theme': 'night', 'speed': 240, 'enemy_hp': 2.0, 'hp_ramp': 18.0, 'boss_at': 13600,
        'events': [
            gates(500, add(-10), add(10)),
            gates(900, add(8), add(-15)),
            splitter(1700, C), grunts(1900, C, 16),
            gates(2700, div(2), add(-20)),
            shooter(3400, 'L'), shooter(3400, 'R'), splitter(3700, L), charger(3900, R),
            gates(4700, add(-18), mul(2)),
            shield(5400, C), bomber(5700, FL), bomber(5700, FR),
            crate(6500, 500, 120, C),
            gates(7300, div(2), div(2)),
            gates(7700, add(-10), add(16)),
            splitter(8400, L), splitter(8500, R), grunts(8800, L, 24), grunts(8800, R, 24),
            shield(9500, L), shield(9600, R), shooter(9800, 'L'),
            gates(10500, mul(2), add(-5)),
            charger(11100, L), charger(11200, R), bomber(11400, C), splitter(11700, C),
            gates(12500, add(30), div(2)),
        ],
        'boss': {'sprite': 'boss_devil.png', 'final': True, 'hp': 70000, 'hp_per_soldier': 12,
                 'patterns': ['slam', 'fan', 'summon'], 'cooldown': 1.0,
                 'slam_base': 12, 'slam_ratio': 0.16, 'fan_count': 7, 'summon': ['grunt', 'charger', 'grunt'],
                 'phase2': {'sprite': 'boss_devil2.png', 'hp_mult': 2.2, 'cooldown': 0.8, 'speed': 1.2, 'fan_count': 9,
                            'patterns': ['wall', 'hell', 'fan', 'hell', 'summon', 'wall', 'slam']}},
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
