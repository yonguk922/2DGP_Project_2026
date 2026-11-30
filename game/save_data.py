"""JSON 저장 / 불러오기: 코인, 업그레이드 레벨, 최고 기록, 음소거 설정."""
import json
import os

import config

PATH = os.path.join(config.BASE, 'save.json')
DEFAULT = {
    'coins': 0,
    'start_level': 0,       # 시작 병사 수
    'fire_level': 0,        # 발사 속도
    'power_level': 0,       # 총알 공격력
    'best_soldiers': 0,     # 최고 기록: 최대 병사 수
    'cleared_stage': 0,     # 최고 기록: 클리어한 스테이지
    'muted': False,
}
UPGRADES = ('start', 'fire', 'power')
MAX_LEVEL = 5
START_SOLDIERS = 10
START_PER_LEVEL = 5         # 레벨당 시작 병사 +5
FIRE_PER_LEVEL = 0.10       # 레벨당 발사 속도 +10%
POWER_PER_LEVEL = 0.20      # 레벨당 공격력 +20%
COST_STEP = 100

data = dict(DEFAULT)
demo = False                # python main.py --demo
DEMO_LEVEL = 3              # 데모 모드의 업그레이드 레벨
_demo_ready = False


def load():
    """저장 파일이 없거나 값이 이상하면 해당 항목은 기본값을 쓴다.
    데모 모드에서는 파일 대신 미리 업그레이드한 임시 데이터를 쓴다."""
    global data, _demo_ready
    if demo:
        if not _demo_ready:
            data = dict(DEFAULT, coins=1000)
            for key in UPGRADES:
                data[key + '_level'] = DEMO_LEVEL
            _demo_ready = True
        return data
    data = dict(DEFAULT)
    try:
        with open(PATH, 'r', encoding='utf-8') as f:
            saved = json.load(f)
    except (OSError, ValueError):
        return data
    if isinstance(saved, dict):
        for key, default in DEFAULT.items():
            v = saved.get(key, default)
            if isinstance(default, bool):
                data[key] = bool(v)
            elif isinstance(v, int) and v >= 0:
                data[key] = v
        for key in UPGRADES:
            data[key + '_level'] = min(data[key + '_level'], MAX_LEVEL)
    return data


def save():
    if demo:
        return
    try:
        with open(PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def reset():
    """진행도 초기화 (음소거 설정은 유지)."""
    global data
    muted = data.get('muted', False)
    data = dict(DEFAULT)
    data['muted'] = muted
    save()


# ---------------------------------------------------------------- 업그레이드
def level(key):
    return data[key + '_level']


def upgrade_cost(key):
    return COST_STEP * (level(key) + 1)


def try_upgrade(key):
    if level(key) >= MAX_LEVEL or data['coins'] < upgrade_cost(key):
        return False
    data['coins'] -= upgrade_cost(key)
    data[key + '_level'] += 1
    save()
    return True


def start_soldiers():
    return START_SOLDIERS + START_PER_LEVEL * level('start')


def fire_rate():
    return 1.0 + FIRE_PER_LEVEL * level('fire')


def damage_mult():
    return 1.0 + POWER_PER_LEVEL * level('power')


# ---------------------------------------------------------------- 진행도
def stage_unlocked(n):
    return demo or n <= data['cleared_stage'] + 1


def next_stage():
    """타이틀의 '게임 시작'이 이어서 시작할 스테이지."""
    if data['cleared_stage'] >= config.LAST_STAGE:
        return 1
    return data['cleared_stage'] + 1


def record_result(stage_no, cleared, peak_soldiers, earned):
    """한 판의 결과를 저장한다. 병사 수 신기록이면 True."""
    data['coins'] += earned
    new_record = peak_soldiers > data['best_soldiers']
    if new_record:
        data['best_soldiers'] = peak_soldiers
    if cleared:
        data['cleared_stage'] = max(data['cleared_stage'], stage_no)
    save()
    return new_record
