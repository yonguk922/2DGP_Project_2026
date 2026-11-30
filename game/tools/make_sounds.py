"""배경음·효과음을 코드로 합성하는 스크립트 (표준 라이브러리만 사용, 저작권 걱정 없는 자체 제작 음원).

실행:  python tools/make_sounds.py
결과:  assets/sound/*.wav  (22050Hz, 16bit, mono)
"""
import array
import math
import os
import random
import wave

OUT = os.path.join(os.path.dirname(__file__), '..', 'assets', 'sound')
RATE = 22050
rnd = random.Random(2026)


def buf(sec):
    return [0.0] * int(RATE * sec)


def osc(kind, phase):
    p = phase % 1.0
    if kind == 'sine':
        return math.sin(math.tau * p)
    if kind == 'square':
        return 1.0 if p < 0.5 else -1.0
    if kind == 'pulse':
        return 1.0 if p < 0.25 else -1.0
    if kind == 'tri':
        return 4 * abs(p - 0.5) - 1
    if kind == 'saw':
        return 2 * p - 1
    raise ValueError(kind)


def tone(out, at, dur, f0, f1=None, vol=0.5, kind='square', attack=0.005, decay=1.5):
    """at초부터 dur초 동안 f0→f1 로 변하는 음을 더한다."""
    f1 = f0 if f1 is None else f1
    n, start, phase = int(dur * RATE), int(at * RATE), 0.0
    for i in range(n):
        t = i / n
        phase += (f0 + (f1 - f0) * t) / RATE
        env = min(1.0, i / (attack * RATE + 1)) * (1 - t) ** decay
        out[(start + i) % len(out)] += osc(kind, phase) * env * vol


def noise(out, at, dur, vol=0.5, decay=2.0, smooth=0.0):
    """잡음. smooth(0~1)가 클수록 낮고 둔한 소리."""
    n, start, last = int(dur * RATE), int(at * RATE), 0.0
    for i in range(n):
        t = i / n
        last = last * smooth + (rnd.random() * 2 - 1) * (1 - smooth)
        out[(start + i) % len(out)] += last * (1 - t) ** decay * vol * (1 + 2 * smooth)


def save(name, out):
    peak = max(1.0, max(abs(v) for v in out))
    data = array.array('h', (int(v / peak * 30000) for v in out))
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())


# ---------------------------------------------------------------- 효과음
def make_sfx():
    s = buf(0.08); tone(s, 0, 0.08, 900, 300, 0.7, 'square', decay=2); save('shot_pistol', s)
    s = buf(0.06); tone(s, 0, 0.06, 1400, 600, 0.5, 'pulse'); noise(s, 0, 0.04, 0.4); save('shot_mg', s)
    s = buf(0.25); tone(s, 0, 0.25, 1800, 900, 0.35, 'saw', decay=0.8); tone(s, 0, 0.25, 220, 200, 0.5, 'square', decay=0.8); save('laser', s)
    s = buf(0.35); noise(s, 0, 0.35, 0.9, 2.0, 0.6); tone(s, 0, 0.25, 110, 40, 0.6, 'tri'); save('explosion', s)
    s = buf(0.4)
    for i, f in enumerate((523, 659, 784, 1047)):                     # 상승음
        tone(s, i * 0.07, 0.16, f, vol=0.45, kind='square')
    save('gate_up', s)
    s = buf(0.45)
    for i, f in enumerate((523, 415, 330, 247)):                      # 하강음
        tone(s, i * 0.08, 0.18, f, vol=0.5, kind='saw')
    save('gate_down', s)
    s = buf(0.3); tone(s, 0, 0.3, 400, 1600, 0.6, 'tri', decay=1); save('gate_flip', s)
    s = buf(0.14); tone(s, 0, 0.12, 500, 120, 0.6, 'tri'); noise(s, 0, 0.1, 0.4); save('enemy_die', s)
    s = buf(0.2); tone(s, 0, 0.2, 330, 110, 0.6, 'square'); save('soldier_lost', s)
    s = buf(0.07); tone(s, 0, 0.07, 220, 140, 0.6, 'tri'); noise(s, 0, 0.03, 0.3); save('boss_hit', s)
    s = buf(0.6)
    for i in range(3):                                                # 경고음
        tone(s, i * 0.19, 0.13, 880, 860, 0.55, 'square', decay=0.4)
    save('warning', s)
    s = buf(0.5); noise(s, 0, 0.5, 1.0, 2.0, 0.85); tone(s, 0, 0.4, 90, 30, 1.0, 'sine'); save('boss_slam', s)
    s = buf(1.4)
    for i in range(7):
        noise(s, i * 0.16, 0.45, 0.6, 2.0, 0.7)
        tone(s, i * 0.16, 0.2, 200 - i * 18, 50, 0.4, 'tri')
    save('boss_die', s)
    s = buf(0.55)
    for i, f in enumerate((392, 523, 659, 784, 1047)):
        tone(s, i * 0.07, 0.2, f, f * 1.02, 0.45, 'pulse')
    save('weapon_up', s)
    s = buf(1.3)
    for at, f, d in ((0, 523, .15), (.15, 659, .15), (.3, 784, .15), (.45, 1047, .3), (.78, 880, .12), (.9, 1047, .4)):
        tone(s, at, d, f, vol=0.45, kind='square', decay=0.8)
        tone(s, at, d, f / 2, vol=0.35, kind='tri', decay=0.8)
    save('clear', s)
    s = buf(1.2)
    for at, f, d in ((0, 392, .25), (.25, 370, .25), (.5, 349, .25), (.75, 262, .45)):
        tone(s, at, d, f, f * 0.97, 0.5, 'saw', decay=0.7)
    save('fail', s)
    s = buf(0.06); tone(s, 0, 0.06, 660, 880, 0.5, 'tri'); save('select', s)
    s = buf(0.3); tone(s, 0, 0.1, 988, vol=0.4); tone(s, 0.08, 0.22, 1319, vol=0.4); save('upgrade', s)
    s = buf(0.18); tone(s, 0, 0.18, 180, 150, 0.6, 'square', decay=0.5); save('deny', s)


# ---------------------------------------------------------------- 배경음 (반복 재생)
def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def make_bgm(name, bpm, chords, melody, drums, lead='pulse', bars_repeat=2):
    """chords: 마디마다 (근음 MIDI, 단조 여부).  melody: 8분음표 단위 음(None=쉼)."""
    step = 60.0 / bpm / 2                       # 8분음표 길이
    bars = len(chords) * bars_repeat
    out = buf(bars * 8 * step)
    for bar in range(bars):
        root, minor = chords[bar % len(chords)]
        third = 3 if minor else 4
        for i in range(8):
            at = (bar * 8 + i) * step
            # 베이스
            bass = root - 24 + (12 if i % 2 else 0)
            tone(out, at, step * 0.9, midi(bass), vol=0.34, kind='tri', decay=0.8)
            # 화음 아르페지오
            arp = (0, third, 7, 12)[i % 4]
            tone(out, at, step * 0.7, midi(root + arp), vol=0.07, kind='square', decay=1.2)
            # 멜로디 (두 번째 반복에서만 더 크게)
            note = melody[(bar % len(chords)) * 8 + i]
            if note is not None:
                tone(out, at, step * 1.5, midi(note), vol=0.17 if bar < len(chords) else 0.2,
                     kind=lead, decay=1.0)
            # 드럼
            hit = drums[i]
            if 'k' in hit:
                tone(out, at, 0.12, 130, 45, 0.55, 'sine', decay=1.5)
            if 's' in hit:
                noise(out, at, 0.12, 0.22, 2.5)
            if 'h' in hit:
                noise(out, at, 0.03, 0.09, 1.5)
    save(name, out)


def make_music():
    N = None
    make_bgm('bgm_title', 108, [(60, False), (57, True), (53, False), (55, False)],
             [76, N, 79, N, 76, 74, 72, N,   72, N, 76, N, 74, N, 69, N,
              69, N, 72, N, 77, 76, 74, N,   74, N, 79, N, 77, 76, 74, N],
             ('kh', 'h', 'h', 'h', 'sh', 'h', 'h', 'h'), lead='tri')
    make_bgm('bgm_run', 138, [(57, True), (53, False), (60, False), (55, False)],
             [69, 72, 76, N, 74, 72, 74, N,   77, N, 76, 72, 69, N, 72, N,
              76, 79, 76, N, 72, 74, 76, N,   74, N, 71, 74, 79, 77, 74, N],
             ('kh', 'h', 'sh', 'h', 'kh', 'kh', 'sh', 'h'))
    make_bgm('bgm_boss', 156, [(52, True), (53, False), (52, True), (50, True)],
             [76, N, 76, 75, 76, N, 71, N,   77, N, 77, 76, 77, N, 72, N,
              76, 79, 83, N, 82, 79, 76, N,   74, 77, 81, N, 80, 77, 74, 71],
             ('kh', 'kh', 'sh', 'h', 'kh', 'h', 'sh', 'kh'), lead='square')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    make_sfx()
    make_music()
    files = os.listdir(OUT)
    print('sounds done:', len(files), '%.1f MB' % (sum(os.path.getsize(os.path.join(OUT, f)) for f in files) / 1e6))
