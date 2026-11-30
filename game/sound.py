"""배경음(BGM) / 효과음 관리.

- 소리 파일은 tools/make_sounds.py 로 직접 합성한 WAV (assets/sound).
- 오디오 장치가 없어도 게임은 소리 없이 그대로 실행된다.
- 같은 효과음이 한꺼번에 겹치지 않도록 최소 재생 간격을 둔다.
"""
import time

import config
import save_data

BGM_VOLUME = 40
# 이름: (음량 0~128, 최소 재생 간격 초)
SFX = {
    'shot_pistol': (14, 0.12),
    'shot_mg': (12, 0.10),
    'shot_cannon': (38, 0.25),
    'explosion': (40, 0.12),
    'gate_up': (80, 0.05),
    'gate_down': (80, 0.05),
    'gate_flip': (70, 0.10),
    'enemy_die': (34, 0.07),
    'soldier_lost': (60, 0.12),
    'boss_hit': (26, 0.12),
    'warning': (70, 0.30),
    'boss_slam': (80, 0.20),
    'boss_die': (90, 0.50),
    'weapon_up': (90, 0.20),
    'clear': (90, 0.50),
    'fail': (90, 0.50),
    'select': (50, 0.03),
    'upgrade': (80, 0.05),
    'deny': (60, 0.10),
}
BGMS = ('bgm_title', 'bgm_run', 'bgm_boss')

_sfx = {}
_bgm = {}
_last = {}
_current = None
_paused = False
enabled = False


def init():
    """open_canvas() 다음에 한 번 호출한다."""
    global enabled
    try:
        from pico2d import load_music, load_wav
        for name, (volume, _) in SFX.items():
            w = load_wav(config.sound_path(name + '.wav'))
            w.set_volume(volume)
            _sfx[name] = w
        for name in BGMS:
            _bgm[name] = load_music(config.sound_path(name + '.wav'))
        enabled = True
    except (OSError, IOError) as e:
        print('소리를 사용할 수 없어 무음으로 실행합니다:', e)
        enabled = False


def play(name):
    if not enabled or save_data.data.get('muted'):
        return
    now = time.time()
    if now - _last.get(name, 0.0) < SFX[name][1]:
        return
    _last[name] = now
    _sfx[name].play()


def music(name):
    """배경음 교체. 같은 곡이면 이어서 재생한다. None 이면 정지."""
    global _current, _paused
    if name == _current:
        return
    _current = name
    _paused = False
    _apply_music()


def _apply_music():
    if not enabled:
        return
    from sdl2.sdlmixer import Mix_HaltMusic, Mix_ResumeMusic
    Mix_HaltMusic()
    Mix_ResumeMusic()
    if _current and not save_data.data.get('muted'):
        m = _bgm[_current]
        m.set_volume(BGM_VOLUME)
        m.repeat_play()
        if _paused:
            m.pause()


def pause_music():
    global _paused
    _paused = True
    if enabled and _current:
        _bgm[_current].pause()


def resume_music():
    global _paused
    _paused = False
    if enabled and _current:
        _bgm[_current].resume()


def toggle_mute():
    save_data.data['muted'] = not save_data.data.get('muted')
    save_data.save()
    if enabled and save_data.data['muted']:
        from sdl2.sdlmixer import Mix_HaltChannel
        Mix_HaltChannel(-1)
    _apply_music()


def shutdown():
    """close_canvas() 전에 소리 객체를 정리한다."""
    global enabled, _current
    if enabled:
        from sdl2.sdlmixer import Mix_HaltMusic, Mix_HaltChannel
        Mix_HaltMusic()
        Mix_HaltChannel(-1)
    _sfx.clear()
    _bgm.clear()
    _current = None
    enabled = False
