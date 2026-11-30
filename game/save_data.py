"""게임 진행도 저장 / 불러오기 (pickle 모듈): 코인, 업그레이드 레벨, 최고 기록, 음소거 설정.

진행도는 GameState 객체 하나에 담긴다. 각 화면은 game_state() 로 이 객체를 가져와 쓰고,
save() 는 객체를 pickle 로 파일(save.pickle)에 저장한다.
pickle 은 저장할 때 __getstate__() 가 돌려주는 값만 기록하고, 불러올 때 __setstate__() 로 되살린다.
"""
import json
import os
import pickle

import config

PATH = os.path.join(config.BASE, 'save.pickle')
LEGACY_PATH = os.path.join(config.BASE, 'save.json')   # 이전 버전의 저장 파일 (처음 한 번 읽어 온다)
UPGRADES = ('start', 'fire', 'power')
MAX_LEVEL = 5
START_SOLDIERS = 10
START_PER_LEVEL = 5         # 레벨당 시작 병사 +5
FIRE_PER_LEVEL = 0.10       # 레벨당 발사 속도 +10%
POWER_PER_LEVEL = 0.20      # 레벨당 공격력 +20%
COST_STEP = 100


class GameState:
    """저장되는 게임 진행도."""

    def __init__(self):
        self.coins = 0
        self.start_level = 0        # 시작 병사 수 업그레이드
        self.fire_level = 0         # 발사 속도 업그레이드
        self.power_level = 0        # 공격력 업그레이드
        self.best_soldiers = 0      # 최고 기록: 최대 병사 수
        self.cleared_stage = 0      # 최고 기록: 클리어한 스테이지
        self.muted = False

    def __getstate__(self):
        """저장할 값 (pickle.dump 가 호출한다)."""
        return {
            'coins': self.coins,
            'start_level': self.start_level,
            'fire_level': self.fire_level,
            'power_level': self.power_level,
            'best_soldiers': self.best_soldiers,
            'cleared_stage': self.cleared_stage,
            'muted': self.muted,
        }

    def __setstate__(self, state):
        """저장된 값 되살리기 (pickle.load 가 호출한다). 없거나 이상한 항목은 기본값을 쓴다."""
        self.__init__()
        if not isinstance(state, dict):
            return
        for name, default in self.__getstate__().items():
            value = state.get(name, default)
            if isinstance(default, bool):
                setattr(self, name, bool(value))
            elif isinstance(value, int) and value >= 0:
                setattr(self, name, value)
        for key in UPGRADES:
            name = key + '_level'
            setattr(self, name, min(getattr(self, name), MAX_LEVEL))


_state = GameState()
demo = False                # python main.py --demo
DEMO_LEVEL = 3              # 데모 모드의 업그레이드 레벨
_demo_ready = False


def game_state():
    """현재 게임 진행도(GameState 객체)."""
    return _state


def set_state(state):
    global _state
    _state = state


def load():
    """저장 파일이 없거나 깨져 있으면 처음 상태로 시작한다.
    데모 모드에서는 파일 대신 미리 업그레이드한 임시 진행도를 쓴다."""
    global _demo_ready
    if demo:
        if not _demo_ready:
            state = GameState()
            state.coins = 1000
            for key in UPGRADES:
                setattr(state, key + '_level', DEMO_LEVEL)
            set_state(state)
            _demo_ready = True
        return _state
    set_state(GameState())
    if os.path.exists(PATH):
        try:
            with open(PATH, 'rb') as f:
                loaded = pickle.load(f)
        except Exception:               # 깨진 파일은 여러 종류의 예외를 낼 수 있다
            return _state
        if isinstance(loaded, GameState):
            set_state(loaded)
    elif os.path.exists(LEGACY_PATH):
        _load_legacy()
    return _state


def _load_legacy():
    """예전 JSON 저장 기록을 이어받아 pickle 파일로 옮긴다."""
    try:
        with open(LEGACY_PATH, 'r', encoding='utf-8') as f:
            saved = json.load(f)
    except (OSError, ValueError):
        return
    _state.__setstate__(saved)
    save()


def save():
    if demo:
        return
    try:
        with open(PATH + '.tmp', 'wb') as f:
            pickle.dump(_state, f)
        os.replace(PATH + '.tmp', PATH)         # 저장 도중에 꺼져도 기존 파일은 남는다
    except OSError:
        pass


def reset():
    """진행도 초기화 (음소거 설정은 유지)."""
    state = GameState()
    state.muted = _state.muted
    set_state(state)
    save()


# ---------------------------------------------------------------- 업그레이드
def level(key):
    return getattr(_state, key + '_level')


def upgrade_cost(key):
    return COST_STEP * (level(key) + 1)


def try_upgrade(key):
    if level(key) >= MAX_LEVEL or _state.coins < upgrade_cost(key):
        return False
    _state.coins -= upgrade_cost(key)
    setattr(_state, key + '_level', level(key) + 1)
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
    return demo or n <= _state.cleared_stage + 1


def next_stage():
    """타이틀의 '게임 시작'이 이어서 시작할 스테이지."""
    if _state.cleared_stage >= config.LAST_STAGE:
        return 1
    return _state.cleared_stage + 1


def record_result(stage_no, cleared, peak_soldiers, earned):
    """한 판의 결과를 저장한다. 병사 수 신기록이면 True."""
    _state.coins += earned
    new_record = peak_soldiers > _state.best_soldiers
    if new_record:
        _state.best_soldiers = peak_soldiers
    if cleared:
        _state.cleared_stage = max(_state.cleared_stage, stage_no)
    save()
    return new_record
