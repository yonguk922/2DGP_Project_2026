"""게임 이미지 리소스를 코드로 생성하는 스크립트 (PIL 사용).

실행:  python tools/make_assets.py
결과:  assets/*.png
- 4배 크게 그린 뒤 줄여서(슈퍼샘플링) 가장자리를 부드럽게 만든다.
- 한글 문구는 pico2d 폰트가 한글을 못 그리므로 PNG 이미지로 미리 만들어 둔다.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.join(os.path.dirname(__file__), '..', 'assets')
os.makedirs(OUT, exist_ok=True)
SS = 4  # 슈퍼샘플링 배율

NAVY = (21, 25, 46)
CREAM = (246, 242, 232)
YELLOW = (255, 210, 63)
BLUE = (74, 139, 255)
BLUE_D = (30, 70, 160)
RED = (232, 90, 60)
RED_D = (130, 35, 25)
CORAL = (255, 107, 91)
SEA = (43, 92, 158)
ROAD = (144, 150, 166)


def canvas(w, h):
    return Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0))


def finish(img, name):
    w, h = img.size[0] // SS, img.size[1] // SS
    img.resize((w, h), Image.LANCZOS).save(os.path.join(OUT, name))


def circ(d, cx, cy, r, fill, outline=None, width=2):
    d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS],
              fill=fill, outline=outline, width=width * SS if outline else 0)


def rect(d, x0, y0, x1, y1, fill, radius=0, outline=None, width=2):
    box = [x0 * SS, y0 * SS, x1 * SS, y1 * SS]
    if radius:
        d.rounded_rectangle(box, radius=radius * SS, fill=fill, outline=outline,
                            width=width * SS if outline else 0)
    else:
        d.rectangle(box, fill=fill, outline=outline, width=width * SS if outline else 0)


# ---------------------------------------------------------------- 병사 (달리기 4 + 사격 2 프레임)
def draw_flash(d, x, y, r):
    d.polygon([((x + (r if k % 2 == 0 else r * 0.4) * math.cos(k * math.pi / 4)) * SS,
                (y + (r if k % 2 == 0 else r * 0.4) * math.sin(k * math.pi / 4)) * SS) for k in range(8)],
              fill=(255, 240, 140, 255), outline=(255, 150, 30, 255))


def make_soldiers():
    """일반 병사(soldier) / 기관총병(soldier_mg)."""
    S = 40
    swing = [-4, 0, 4, 0]
    for tier, name in ((1, 'soldier.png'), (2, 'soldier_mg.png')):
        img = canvas(S * 6, S)
        d = ImageDraw.Draw(img)
        for f in range(6):
            shooting = f >= 4
            step = 0 if shooting else swing[f]
            recoil = 3 if f == 4 else (1 if f == 5 else 0)
            cx, cy = f * S + S / 2, S / 2 + 2 + recoil
            if tier == 1:
                circ(d, cx - 13, cy + step, 4.5, BLUE_D)
                circ(d, cx + 13, cy - step, 4.5, BLUE_D)
                circ(d, cx, cy, 12, BLUE, NAVY, 2)
                circ(d, cx, cy - 1, 7, (140, 185, 255), NAVY, 1)
                rect(d, cx - 1.5, cy - 18, cx + 1.5, cy - 6, NAVY)
                muzzle = [(cx, cy - 18)]
            else:
                teal, teal_d = (38, 190, 170), (16, 100, 95)
                circ(d, cx - 13, cy + step, 4.5, teal_d)
                circ(d, cx + 13, cy - step, 4.5, teal_d)
                circ(d, cx, cy, 13, teal, NAVY, 2)
                circ(d, cx, cy + 1, 7, (150, 240, 220), NAVY, 1)
                for gx in (-6, 6):                       # 쌍열 기관총
                    rect(d, cx + gx - 2.5, cy - 20, cx + gx + 2.5, cy - 3, NAVY, 1)
                    rect(d, cx + gx - 1, cy - 19, cx + gx + 1, cy - 12, (190, 200, 215))
                muzzle = [(cx - 6, cy - 20), (cx + 6, cy - 20)]
            if f == 4:
                for mx, my in muzzle:
                    draw_flash(d, mx, max(6, my - 1), 5.5)
        finish(img, name)


def make_robot():
    """레이저 로봇 (걷기 4 + 발사 2 프레임)."""
    S = 96
    img = canvas(S * 6, S)
    d = ImageDraw.Draw(img)
    swing = [-5, 0, 5, 0]
    STEEL, STEEL_D, LIGHT = (150, 164, 196), (84, 94, 128), (206, 216, 238)
    for f in range(6):
        firing = f >= 4
        step = 0 if firing else swing[f]
        cx, cy = f * S + S / 2, S / 2 + 6
        for sx in (-1, 1):                                   # 다리
            fy = cy + 18 + step * sx
            rect(d, cx + sx * 12 - 8, fy, cx + sx * 12 + 8, fy + 20, STEEL_D, 6, NAVY, 2)
        for sx in (-1, 1):                                   # 어깨와 팔 포
            ax = cx + sx * 31
            rect(d, ax - 6, cy - 34, ax + 6, cy + 2, STEEL_D, 4, NAVY, 2)
            rect(d, ax - 2.5, cy - 31, ax + 2.5, cy - 12, (255, 110, 130) if firing else (120, 220, 255))
            rect(d, ax - 13, cy - 8, ax + 13, cy + 18, BLUE, 8, NAVY, 2)
        rect(d, cx - 24, cy - 18, cx + 24, cy + 26, STEEL, 12, NAVY, 3)      # 몸통
        rect(d, cx - 15, cy - 8, cx + 15, cy + 16, LIGHT, 8, NAVY, 1)
        core = (255, 70, 110) if firing else (90, 230, 255)
        circ(d, cx, cy + 4, 8 + (1.5 if f == 4 else 0), core, NAVY, 2)
        circ(d, cx - 2, cy + 2, 2.5, 'white')
        rect(d, cx - 6, cy - 42, cx + 6, cy - 16, STEEL_D, 3, NAVY, 2)      # 중앙 레이저 포
        circ(d, cx, cy - 40, 5, core, NAVY, 1)
        if f == 4:
            draw_flash(d, cx, cy - 42, 12)
    finish(img, 'robot.png')

    # 레이저 빔: 가로 방향 그라데이션 (세로로 늘려서 쓴다)
    beam = Image.new('RGBA', (34, 8), (0, 0, 0, 0))
    bd = ImageDraw.Draw(beam)
    for x in range(34):
        k = 1 - abs(x - 16.5) / 17
        color = (255, int(60 + 195 * max(0, k - 0.5) * 2), int(110 + 145 * max(0, k - 0.5) * 2),
                 int(255 * min(1.0, k * 1.6)))
        bd.line([x, 0, x, 7], fill=color)
    beam.save(os.path.join(OUT, 'laser.png'))


# ---------------------------------------------------------------- 일반 적 (4프레임)
def make_grunt():
    S = 36
    img = canvas(S * 4, S)
    d = ImageDraw.Draw(img)
    bob = [0, -1.5, 0, 1.5]
    for f in range(4):
        ox = f * S
        cx, cy = ox + S / 2, S / 2 + bob[f]
        circ(d, cx - 12, cy + 3 - bob[f], 4, RED_D)
        circ(d, cx + 12, cy + 3 - bob[f], 4, RED_D)
        circ(d, cx, cy, 13, RED, NAVY, 2)
        # 화난 눈
        circ(d, cx - 5, cy + 1, 3.2, 'white')
        circ(d, cx + 5, cy + 1, 3.2, 'white')
        circ(d, cx - 5, cy + 2, 1.5, NAVY)
        circ(d, cx + 5, cy + 2, 1.5, NAVY)
        d.line([(cx - 10) * SS, (cy - 7) * SS, (cx - 2) * SS, (cy - 2) * SS], fill=NAVY, width=2 * SS)
        d.line([(cx + 10) * SS, (cy - 7) * SS, (cx + 2) * SS, (cy - 2) * SS], fill=NAVY, width=2 * SS)
    finish(img, 'enemy_grunt.png')


# ---------------------------------------------------------------- 돌진형 (4프레임)
def make_charger():
    S = 56
    img = canvas(S * 4, S)
    d = ImageDraw.Draw(img)
    pulse = [0, 1.5, 3, 1.5]
    ORANGE = (255, 150, 40)
    for f in range(4):
        ox = f * S
        cx, cy = ox + S / 2, S / 2 + 3
        # 뿔
        d.polygon([(cx - 18) * SS, (cy - 10) * SS, (cx - 10) * SS, (cy - 22 - pulse[f]) * SS,
                   (cx - 5) * SS, (cy - 10) * SS], fill=CREAM, outline=NAVY)
        d.polygon([(cx + 18) * SS, (cy - 10) * SS, (cx + 10) * SS, (cy - 22 - pulse[f]) * SS,
                   (cx + 5) * SS, (cy - 10) * SS], fill=CREAM, outline=NAVY)
        circ(d, cx, cy, 20 + pulse[f] * 0.3, ORANGE, NAVY, 2)
        circ(d, cx - 7, cy - 1, 4, 'white')
        circ(d, cx + 7, cy - 1, 4, 'white')
        circ(d, cx - 7, cy, 2, RED_D)
        circ(d, cx + 7, cy, 2, RED_D)
        d.line([(cx - 13) * SS, (cy - 9) * SS, (cx - 3) * SS, (cy - 4) * SS], fill=NAVY, width=3 * SS)
        d.line([(cx + 13) * SS, (cy - 9) * SS, (cx + 3) * SS, (cy - 4) * SS], fill=NAVY, width=3 * SS)
        rect(d, cx - 8, cy + 7, cx + 8, cy + 12, NAVY, 2)
    finish(img, 'enemy_charger.png')


# ---------------------------------------------------------------- 원거리형 (4프레임)
def make_shooter():
    S = 52
    img = canvas(S * 4, S)
    d = ImageDraw.Draw(img)
    recoil = [0, 3, 1, 0]
    PURPLE = (150, 90, 210)
    for f in range(4):
        ox = f * S
        cx, cy = ox + S / 2, S / 2 - 2
        # 포신 (아래쪽으로 발사)
        rect(d, cx - 5, cy + 6 - recoil[f], cx + 5, cy + 26 - recoil[f], NAVY, 2)
        circ(d, cx, cy, 17, PURPLE, NAVY, 2)
        circ(d, cx - 6, cy - 2, 3.5, 'white')
        circ(d, cx + 6, cy - 2, 3.5, 'white')
        circ(d, cx - 6, cy - 1, 1.6, NAVY)
        circ(d, cx + 6, cy - 1, 1.6, NAVY)
        d.line([(cx - 11) * SS, (cy - 9) * SS, (cx - 3) * SS, (cy - 5) * SS], fill=NAVY, width=2 * SS)
        d.line([(cx + 11) * SS, (cy - 9) * SS, (cx + 3) * SS, (cy - 5) * SS], fill=NAVY, width=2 * SS)
        # 모자
        rect(d, cx - 12, cy - 18, cx + 12, cy - 12, (90, 50, 140), 3, NAVY, 1)
    finish(img, 'enemy_shooter.png')


# ---------------------------------------------------------------- 방패병 / 폭탄병 / 분열병 (4프레임)
def eyes(d, cx, cy, gap, r, pupil=NAVY):
    for sx in (-1, 1):
        circ(d, cx + sx * gap, cy, r, 'white')
        circ(d, cx + sx * gap, cy + 1, r * 0.5, pupil)
        d.line([(cx + sx * (gap + r + 2)) * SS, (cy - r - 3) * SS, (cx + sx * (gap - r)) * SS, (cy - r + 1) * SS],
               fill=NAVY, width=2 * SS)


def make_shield():
    S = 76
    img = canvas(S * 4, S)
    d = ImageDraw.Draw(img)
    bob = [0, -1, 0, 1]
    for f in range(4):
        cx, cy = f * S + S / 2, S / 2 - 6 + bob[f]
        circ(d, cx, cy, 25, (120, 130, 150), NAVY, 2)
        rect(d, cx - 20, cy - 25, cx + 20, cy - 15, (80, 88, 108), 5, NAVY, 2)
        eyes(d, cx, cy - 4, 9, 5, RED_D)
        # 앞을 막는 커다란 방패
        rect(d, cx - 32, cy + 10, cx + 32, cy + 34, (180, 190, 210), 8, NAVY, 3)
        rect(d, cx - 26, cy + 16, cx + 26, cy + 28, (140, 150, 175), 4)
        for bx in (-22, 0, 22):
            circ(d, cx + bx, cy + 22, 3.5, YELLOW, NAVY, 1)
    finish(img, 'enemy_shield.png')


def make_bomber():
    S = 46
    img = canvas(S * 4, S)
    d = ImageDraw.Draw(img)
    for f in range(4):
        cx, cy = f * S + S / 2, S / 2 + 3
        body = (60, 62, 80) if f % 2 == 0 else (150, 45, 45)      # 점멸
        circ(d, cx, cy, 17, body, NAVY, 2)
        circ(d, cx - 6, cy - 7, 4, (180, 185, 210))
        rect(d, cx - 5, cy - 21, cx + 5, cy - 15, (110, 115, 135), 2, NAVY, 1)
        draw_flash(d, cx + (3 if f % 2 else -3), cy - 21, 5 + (f % 2) * 2)
        eyes(d, cx, cy + 1, 6, 4, RED_D)
        rect(d, cx - 6, cy + 9, cx + 6, cy + 12, 'white', 1)
    finish(img, 'enemy_bomber.png')


def make_splitter():
    S = 60
    img = canvas(S * 4, S)
    d = ImageDraw.Draw(img)
    wob = [0, 2, 0, -2]
    GREEN, GREEN_D = (110, 200, 80), (45, 110, 40)
    for f in range(4):
        cx, cy = f * S + S / 2, S / 2
        w = wob[f]
        d.ellipse([(cx - 25 - w) * SS, (cy - 23 + w) * SS, (cx + 25 + w) * SS, (cy + 25 - w) * SS],
                  fill=GREEN, outline=NAVY, width=2 * SS)
        for bx, by in ((-13, 12), (0, 16), (13, 12)):             # 몸속의 작은 적 3마리
            circ(d, cx + bx, cy + by, 5.5, RED, GREEN_D, 1)
        eyes(d, cx, cy - 6, 9, 5.5, GREEN_D)
    finish(img, 'enemy_splitter.png')


# ---------------------------------------------------------------- 보스 (2프레임): 스테이지가 갈수록 무섭게, 6은 귀여운 악마
def poly(d, cx, cy, pts, fill, outline=NAVY, width=3, mirror=False):
    """중심 기준 좌표의 다각형. mirror=True 면 좌우 대칭으로 두 번 그린다."""
    for sx in ((-1, 1) if mirror else (1,)):
        q = [((cx + sx * x) * SS, (cy + y) * SS) for x, y in pts]
        d.polygon(q, fill=fill)
        if outline:
            d.line(q + [q[0]], fill=outline, width=width * SS, joint='curve')


def oval(d, cx, cy, rx, ry, fill, outline=None, width=2):
    d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS],
              fill=fill, outline=outline, width=width * SS if outline else 0)


def stroke(d, cx, cy, pts, fill=NAVY, width=4):
    d.line([((cx + x) * SS, (cy + y) * SS) for x, y in pts], fill=fill, width=width * SS, joint='curve')


def teeth(d, cx, y, half, count, length, fill=(255, 255, 255)):
    """입 가장자리의 이빨 줄. length<0 이면 위로 솟는다."""
    step = half * 2 / count
    for i in range(count):
        x0 = -half + i * step
        poly(d, cx, y, [(x0, 0), (x0 + step, 0), (x0 + step / 2, length)], fill, NAVY, 1)


def glow(img, x, y, r, color, alpha=110):
    """부드러운 빛무리."""
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=color + (alpha,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(r * SS * 0.35)))


def boss_slime(img, d, cx, cy, f):
    """1: 순한 슬라임."""
    green, light = (92, 200, 130), (150, 232, 170)
    squash = 6 if f else 0
    oval(d, cx, cy + 12 + squash / 2, 84 + squash, 74 - squash / 2, green, NAVY, 4)
    oval(d, cx, cy + 26, 62, 48, light)
    oval(d, cx - 44, cy - 26, 14, 9, (220, 255, 230))
    for sx in (-1, 1):
        circ(d, cx + sx * 28, cy - 4, 17, 'white', NAVY, 3)
        circ(d, cx + sx * 28, cy, 10, NAVY)
        circ(d, cx + sx * 28 - 3, cy - 4, 4, 'white')
    if f == 0:
        stroke(d, cx, cy, [(-20, 32), (-10, 40), (0, 42), (10, 40), (20, 32)], width=5)
    else:
        oval(d, cx, cy + 42, 18, 16, NAVY)
        oval(d, cx, cy + 49, 10, 7, CORAL)


def boss_beast(img, d, cx, cy, f):
    """2: 뿔 달린 성난 짐승."""
    skin, light = (240, 140, 60), (255, 180, 100)
    poly(d, cx, cy, [(38, -62), (66, -104), (74, -52)], (255, 236, 200), mirror=True)
    circ(d, cx, cy + 6, 84, skin, NAVY, 4)
    circ(d, cx, cy + 20, 58, light)
    for sx in (-1, 1):
        circ(d, cx + sx * 30, cy - 14, 16, 'white', NAVY, 3)
        circ(d, cx + sx * 27, cy - 11, 7, NAVY)
        stroke(d, cx, cy, [(sx * 54, -44), (sx * 10, -24)], width=9)
    if f == 0:
        rect(d, cx - 36, cy + 24, cx + 36, cy + 46, NAVY, 8)
        teeth(d, cx, cy + 24, 32, 6, 11)
    else:
        rect(d, cx - 40, cy + 20, cx + 40, cy + 64, NAVY, 14)
        circ(d, cx, cy + 54, 13, RED)
        teeth(d, cx, cy + 20, 34, 6, 13)
        teeth(d, cx, cy + 64, 24, 4, -10)


def boss_fiend(img, d, cx, cy, f):
    """3: 송곳니와 가시가 돋은 붉은 괴물."""
    skin, dark = (190, 44, 52), (112, 18, 34)
    for k in range(9):                                   # 등 가시
        a = math.radians(-20 + k * 27.5) if k < 8 else math.radians(200)
        r1 = 108 + (4 if f else 0)
        poly(d, cx, cy, [(78 * math.cos(a - 0.2), 78 * math.sin(a - 0.2)), (r1 * math.cos(a), r1 * math.sin(a)),
                         (78 * math.cos(a + 0.2), 78 * math.sin(a + 0.2))], dark)
    poly(d, cx, cy, [(30, -66), (58, -86), (96, -108), (86, -70), (70, -40)], (60, 40, 50), mirror=True)
    circ(d, cx, cy + 4, 82, skin, NAVY, 4)
    poly(d, cx, cy, [(-62, -34), (0, -4), (62, -34), (40, -52), (0, -30), (-40, -52)], dark, None)
    for sx in (-1, 1):                                   # 노란 눈, 세로 눈동자
        poly(d, cx, cy, [(sx * 52, -30), (sx * 14, -8), (sx * 24, 8), (sx * 48, -2)], (255, 220, 40))
        oval(d, cx + sx * 32, cy - 8, 4, 12, NAVY)
    stroke(d, cx, cy, [(-6, 6), (-3, 14)], width=4)
    stroke(d, cx, cy, [(6, 6), (3, 14)], width=4)
    low = 70 if f else 52
    poly(d, cx, cy, [(-54, 22), (-24, 28), (0, 24), (24, 28), (54, 22), (36, low), (0, low + 8), (-36, low)], NAVY)
    teeth(d, cx, cy + 27, 32, 6, 11)
    poly(d, cx, cy, [(30, 26), (46, 25), (36, 54)], 'white', width=2, mirror=True)      # 큰 송곳니
    teeth(d, cx, cy + low + 4, 24, 5, -13)


def boss_warlord(img, d, cx, cy, f):
    """4: 철갑 투구를 쓴 흉터투성이 전쟁 괴수."""
    skin, steel, steel_d = (64, 108, 74), (122, 130, 148), (66, 72, 92)
    cy += 2
    poly(d, cx, cy, [(60, -36), (108, -62), (104, -104), (84, -74), (46, -66)], (214, 206, 180), mirror=True)
    for sx in (-1, 1):                                   # 어깨 갑옷과 징
        poly(d, cx, cy, [(sx * 62, 18), (sx * 108, 6), (sx * 104, 62), (sx * 66, 74)], steel_d)
        poly(d, cx, cy, [(sx * 92, 14), (sx * 108, -22), (sx * 106, 18)], steel)
        circ(d, cx + sx * 88, cy + 40, 6, steel, NAVY, 2)
    circ(d, cx, cy + 6, 80, skin, NAVY, 4)
    poly(d, cx, cy, [(-80, -10), (-70, -50), (-34, -76), (0, -84), (34, -76), (70, -50), (80, -10),
                     (46, -22), (14, -14), (8, 12), (-8, 12), (-14, -14), (-46, -22)], steel)
    poly(d, cx, cy, [(-8, -82), (0, -110), (8, -82)], steel_d)
    for x, y in ((-54, -40), (-26, -62), (26, -62), (54, -40)):
        circ(d, cx + x, cy + y, 4, steel_d, NAVY, 1)
    for sx in (-1, 1):                                   # 붉게 빛나는 눈
        glow(img, cx + sx * 30, cy - 2, 22, (255, 40, 30), 190)
    d = ImageDraw.Draw(img)
    for sx in (-1, 1):
        poly(d, cx, cy, [(sx * 50, -14), (sx * 14, 0), (sx * 20, 8), (sx * 46, 6)], (255, 70, 40), NAVY, 2)
        circ(d, cx + sx * 30, cy, 3, (255, 240, 180))
    stroke(d, cx, cy, [(44, -34), (22, 34)], (200, 90, 90), 4)       # 흉터
    for k in range(4):
        x, y = 40 - k * 5, -20 + k * 15
        stroke(d, cx, cy, [(x - 7, y - 4), (x + 7, y + 4)], (200, 90, 90), 2)
    low = 76 if f else 58
    poly(d, cx, cy, [(-50, 28), (50, 28), (42, low), (18, low + 8), (-18, low + 8), (-42, low)], (24, 12, 20))
    if f:
        oval(d, cx, cy + 62, 20, 9, (150, 20, 20))
    teeth(d, cx, cy + 28, 46, 7, 13, (230, 222, 190))
    teeth(d, cx, cy + low + 2, 32, 5, -15, (230, 222, 190))
    poly(d, cx, cy, [(46, low), (60, 18), (28, low + 4)], (240, 232, 200), width=2, mirror=True)   # 솟은 엄니
    return d


def boss_reaper(img, d, cx, cy, f):
    """5: 불길에 휩싸인 세 눈의 해골 마왕."""
    for k in range(11):                                  # 보랏빛 불길
        a = math.radians(160 + k * 22)
        r1 = 108 - (k % 2) * 14 + (5 if (k + f) % 2 else -3)
        poly(d, cx, cy + 8, [(70 * math.cos(a - 0.3), 70 * math.sin(a - 0.3)), (r1 * math.cos(a), r1 * math.sin(a)),
                             (70 * math.cos(a + 0.3), 70 * math.sin(a + 0.3))], (104, 24, 140), (40, 0, 60), 2)
    glow(img, cx, cy + 6, 74, (150, 20, 190), 130)
    d = ImageDraw.Draw(img)
    poly(d, cx, cy, [(32, -58), (66, -66), (98, -108), (102, -62), (92, -30), (62, -26)], (30, 20, 34),
         (150, 40, 60), 3, mirror=True)
    bone, shade = (216, 206, 196), (160, 146, 150)
    poly(d, cx, cy, [(-66, -28), (-50, -62), (-18, -76), (18, -76), (50, -62), (66, -28), (60, 12), (42, 28),
                     (38, 46), (-38, 46), (-42, 28), (-60, 12)], bone, NAVY, 4)
    for pts in ([(-40, -66), (-30, -46), (-38, -34), (-28, -20)], [(36, 8), (50, 18), (46, 30)],
                [(8, -74), (14, -60), (6, -52)]):
        stroke(d, cx, cy, pts, (80, 60, 70), 3)
    for x, y in ((-32, -8), (32, -8), (0, -42)):         # 눈구멍 세 개
        rx, ry = (21, 15) if y == -8 else (13, 11)
        oval(d, cx + x, cy + y, rx, ry, (14, 4, 12))
        glow(img, cx + x, cy + y, 17, (255, 20, 20), 235)
        d = ImageDraw.Draw(img)
        oval(d, cx + x, cy + y, 3.5, 7, (255, 200, 120))
    for sx in (-1, 1):
        stroke(d, cx, cy, [(sx * 62, -34), (sx * 12, -18)], (40, 20, 30), 6)
    poly(d, cx, cy, [(0, 6), (-9, 22), (0, 18), (9, 22)], (30, 14, 24), None)
    low = 86 if f else 66
    poly(d, cx, cy, [(-46, 34), (-22, 40), (0, 34), (22, 40), (46, 34), (40, low), (16, low + 12), (0, low + 2),
                     (-16, low + 12), (-40, low)], (26, 0, 10))
    if f:
        glow(img, cx, cy + 62, 24, (255, 60, 0), 210)
        d = ImageDraw.Draw(img)
    teeth(d, cx, cy + 40, 40, 7, 17, bone)
    teeth(d, cx, cy + low + 3, 32, 6, -16, bone)
    for sx in (-1, 1):
        poly(d, cx, cy, [(sx * 40, low - 2), (sx * 56, low + 14), (sx * 30, low + 8)], shade, NAVY, 2)
    return d


def boss_devil(img, d, cx, cy, f, awake=False):
    """6: 귀여운 악마. awake=True 는 2페이즈 모습(커진 날개, 빛무리, 장난기 가득한 표정)."""
    body = (196, 64, 150) if awake else (176, 104, 220)
    light = (255, 150, 205) if awake else (226, 180, 250)
    wing = (96, 24, 76) if awake else (96, 60, 140)
    horn = (255, 96, 96) if awake else (255, 130, 140)
    if awake:
        glow(img, cx, cy + 6, 74, (255, 60, 150), 170)
        d = ImageDraw.Draw(img)
    flap = -8 if f else 0
    reach = 108 if awake else 100
    top = -58 if awake else -36
    poly(d, cx, cy, [(46, -2), (72, top + 8 + flap), (reach, top + flap), (reach - 4, 4 + flap),
                     (reach - 20, -6 + flap), (reach - 24, 24 + flap / 2), (reach - 42, 12), (52, 34)],
         wing, mirror=True)
    stroke(d, cx, cy, [(34, 62), (76, 80), (92, 62)], body, 8)       # 꼬리
    poly(d, cx, cy, [(82, 66), (96, 40), (106, 68), (94, 62)], horn)
    poly(d, cx, cy, [(20, -52), (24, -68), (36, -80), (58, -96), (54, -76), (56, -60), (48, -44)], horn,
         mirror=True)                                    # 작은 뿔
    for sx in (-1, 1):                                   # 발
        oval(d, cx + sx * 24, cy + 76, 17, 11, wing, NAVY, 3)
    oval(d, cx, cy + 8, 68, 66, body, NAVY, 4)
    oval(d, cx, cy + 40, 40, 26, light)
    oval(d, cx - 36, cy - 38, 14, 8, light)
    for sx in (-1, 1):                                   # 크고 반짝이는 눈
        ex, ey = cx + sx * 28, cy - 6
        oval(d, ex, ey, 18, 21, 'white', NAVY, 3)
        oval(d, ex, ey + 3, 12, 15, (190, 30, 90) if awake else (70, 30, 110))
        oval(d, ex, ey + 5, 6, 8, NAVY)
        circ(d, ex - 4, ey - 4, 5, 'white')
        circ(d, ex + 5, ey + 9, 2.5, 'white')
        oval(d, cx + sx * 48, cy + 20, 10, 6, (255, 120, 160))      # 볼터치
        brow = [(sx * 44, -42), (sx * 16, -31)] if awake else [(sx * 42, -35), (sx * 18, -31)]
        stroke(d, cx, cy, brow, width=5)
    if f == 0:
        stroke(d, cx, cy, [(-22, 24), (-10, 33), (0, 35), (10, 33), (22, 24)], width=4)
        poly(d, cx, cy, [(6, 34), (16, 31), (12, 45)], 'white', width=2)             # 덧니
    else:
        poly(d, cx, cy, [(-24, 25), (24, 25), (18, 42), (6, 51), (-6, 51), (-18, 42)], NAVY)
        oval(d, cx, cy + 44, 10, 6, (255, 110, 120))
        poly(d, cx, cy, [(8, 25), (18, 25), (13, 37)], 'white', None)
        poly(d, cx, cy, [(-18, 25), (-8, 25), (-13, 37)], 'white', None)
    stroke(d, cx, cy, [(-98, 72), (-88, -2)], (70, 40, 70), 6)       # 삼지창
    stroke(d, cx, cy, [(-102, -12), (-88, -2), (-74, -14)], horn, 5)
    for tip in ([(-102, -12), (-104, -34)], [(-88, -2), (-90, -32)], [(-74, -14), (-70, -34)]):
        stroke(d, cx, cy, tip, horn, 5)
    oval(d, cx - 91, cy + 24, 11, 11, body, NAVY, 3)                 # 손
    return d


def make_bosses():
    designs = (('boss_1.png', boss_slime), ('boss_2.png', boss_beast), ('boss_3.png', boss_fiend),
               ('boss_4.png', boss_warlord), ('boss_5.png', boss_reaper), ('boss_devil.png', boss_devil),
               ('boss_devil2.png', lambda *a: boss_devil(*a, awake=True)))
    S = 220
    for name, design in designs:
        sheet = Image.new('RGBA', (S * 2 * SS, S * SS), (0, 0, 0, 0))
        for f in range(2):
            frame = canvas(S, S)
            design(frame, ImageDraw.Draw(frame), S / 2, S / 2, f)
            sheet.paste(frame, (f * S * SS, 0))
        finish(sheet, name)


# ---------------------------------------------------------------- 총알 / 게이트 / 효과
def make_misc():
    img = canvas(14, 14)
    d = ImageDraw.Draw(img)
    circ(d, 7, 7, 6, YELLOW, (200, 150, 0), 1)
    finish(img, 'bullet.png')

    img = canvas(16, 16)
    d = ImageDraw.Draw(img)
    circ(d, 8, 8, 7, (255, 60, 160), NAVY, 1)
    circ(d, 8, 8, 3, (255, 200, 230))
    finish(img, 'bullet_enemy.png')

    for name, top, bot, edge in (('gate_blue.png', (90, 150, 255), (50, 110, 230), (20, 50, 130)),
                                 ('gate_red.png', (255, 190, 180), (250, 150, 140), (150, 50, 50)),
                                 ('gate_gold.png', (255, 236, 140), (255, 196, 40), (150, 95, 0))):
        W, H = 392, 110
        img = canvas(W, H)
        d = ImageDraw.Draw(img)
        rect(d, 2, 2, W - 2, H - 2, bot, 14, edge, 3)
        rect(d, 8, 8, W - 8, H // 2, top, 10)
        finish(img, name)

    # 경고 표시 (반투명 빨간 줄무늬)
    img = canvas(64, 64)
    d = ImageDraw.Draw(img)
    rect(d, 0, 0, 64, 64, (255, 60, 60, 255))
    for k in range(-2, 6):
        d.polygon([(k * 20) * SS, 0, (k * 20 + 10) * SS, 0, (k * 20 + 74) * SS, 64 * SS,
                   (k * 20 + 64) * SS, 64 * SS], fill=(255, 220, 220, 255))
    finish(img, 'warning.png')

    # 병사 수 말풍선(둥근 알약)
    img = canvas(120, 44)
    d = ImageDraw.Draw(img)
    rect(d, 1, 1, 119, 43, NAVY, 22, (255, 255, 255, 255), 2)
    finish(img, 'pill.png')

    # 코인
    img = canvas(24, 24)
    d = ImageDraw.Draw(img)
    circ(d, 12, 12, 11, YELLOW, (200, 150, 0), 2)
    circ(d, 12, 12, 6, (255, 235, 140))
    finish(img, 'coin.png')

    # 상단 HUD 바
    img = canvas(1080, 60)
    d = ImageDraw.Draw(img)
    rect(d, 0, -30, 1080, 60, (21, 25, 46, 215), 30)
    finish(img, 'hud_bar.png')

    # 단색 1x1 (HP 바 / 검은 반투명 막)
    for name, col in (('px_white.png', (255, 255, 255, 255)), ('px_black.png', (0, 0, 0, 255)),
                      ('px_red.png', CORAL + (255,)), ('px_green.png', (90, 220, 120, 255)),
                      ('px_yellow.png', YELLOW + (255,)), ('px_purple.png', (170, 60, 220, 255))):
        Image.new('RGBA', (4, 4), col).save(os.path.join(OUT, name))


# ---------------------------------------------------------------- 배경 (세로로 이어 붙는 타일)
def make_bridge():
    themes = {
        'bridge.png': dict(sea=SEA, wave=(90, 140, 200), road=ROAD, line=(125, 131, 148),
                           rail=(212, 216, 224), post=(170, 176, 190), center=CREAM, lamp=None),
        'bridge_sunset.png': dict(sea=(150, 78, 104), wave=(245, 150, 110), road=(160, 140, 142),
                                  line=(136, 116, 122), rail=(240, 204, 180), post=(190, 146, 134),
                                  center=(255, 226, 170), lamp=None),
        'bridge_night.png': dict(sea=(14, 22, 50), wave=(52, 82, 140), road=(80, 86, 108),
                                 line=(66, 72, 92), rail=(120, 128, 156), post=(84, 90, 116),
                                 center=(190, 196, 220), lamp=(255, 220, 120)),
    }
    for name, c in themes.items():
        draw_bridge(name, **c)


def draw_bridge(name, sea, wave, road, line, rail, post, center, lamp):
    W, H = 1080, 900
    img = Image.new('RGBA', (W * SS, H * SS), sea + (255,))
    d = ImageDraw.Draw(img)
    # 바다 물결 (900px 타일이 이음새 없이 이어짐)
    rnd = random.Random(7)
    for k in range(120):
        y = (k * 150 // 8 + rnd.randint(0, 30)) % H
        x = rnd.choice([rnd.randint(5, 90), rnd.randint(965, 1045)])
        d.line([x * SS, y * SS, (x + 26) * SS, y * SS], fill=wave + (255,), width=3 * SS)
    # 다리 상판
    L, R = 140, 940
    rect(d, L, 0, R, H, road)
    for y in range(0, H, 60):            # 널빤지 이음선
        d.line([L * SS, y * SS, R * SS, y * SS], fill=line + (255,), width=2 * SS)
    # 난간
    rect(d, L - 14, 0, L, H, rail)
    rect(d, R, 0, R + 14, H, rail)
    for y in range(0, H, 90):            # 난간 기둥
        rect(d, L - 20, y + 8, L + 2, y + 28, post)
        rect(d, R - 2, y + 8, R + 20, y + 28, post)
        if lamp and y % 180 == 0:        # 밤: 가로등 불빛
            for lx in (L - 9, R + 9):
                circ(d, lx, y + 18, 7, lamp)
    # 중앙선 (주기 180px)
    for y in range(0, H, 180):
        rect(d, 536, y + 20, 544, y + 100, center)
        for lx in (340, 740):            # 옅은 차선
            rect(d, lx - 2, y + 50, lx + 2, y + 90, line)
    img.resize((W, H), Image.LANCZOS).save(os.path.join(OUT, name))


# ---------------------------------------------------------------- 한글 문구 PNG
def find_kr_font(size):
    path = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
    for idx in range(6):
        f = ImageFont.truetype(path, size, index=idx)
        if 'KR' in ' '.join(f.getname()):
            return f
    return ImageFont.truetype(path, size)


def text_png(name, lines, size, pad=8, stroke=0):
    """lines: [(문구, 색)]  가운데 정렬 여러 줄 PNG. stroke>0 이면 어두운 외곽선."""
    f = find_kr_font(size)
    widths, h = [], int(size * 1.35)
    for t, _ in lines:
        widths.append(int(f.getlength(t)))
    W = max(widths) + (pad + stroke) * 2
    H = h * len(lines) + (pad + stroke) * 2
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, (t, c) in enumerate(lines):
        d.text(((W - widths[i]) / 2, pad + stroke + i * h), t, font=f, fill=c,
               stroke_width=stroke, stroke_fill=NAVY)
    img.save(os.path.join(OUT, name))


def logo_png(name, title, size):
    """게임 로고: 기울인 굵은 영문, 금색→주황 그라데이션, 두꺼운 외곽선과 그림자."""
    s = size * SS
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
    inner, outer, drop = s // 22, s // 9, s // 10      # 흰 테두리 / 남색 테두리 / 그림자 간격
    left, top, right, bottom = f.getbbox(title, stroke_width=outer)
    W, H = right - left + drop, bottom - top + drop
    origin = (-left, -top)

    def mask(stroke, offset=0):
        m = Image.new('L', (W, H), 0)
        ImageDraw.Draw(m).text((origin[0] + offset, origin[1] + offset), title, font=f, fill=255,
                               stroke_width=stroke, stroke_fill=255)
        return m

    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    img.paste((0, 0, 0, 150), (0, 0), mask(outer, drop))
    img.paste(NAVY + (255,), (0, 0), mask(outer))
    img.paste((255, 255, 255, 255), (0, 0), mask(inner))
    fill = mask(0)
    y0, y1 = fill.getbbox()[1], fill.getbbox()[3]
    stops = ((0.0, (255, 246, 150)), (0.5, (255, 196, 40)), (0.52, (255, 140, 30)), (1.0, (214, 52, 40)))
    grad = Image.new('RGBA', (W, H))
    gd = ImageDraw.Draw(grad)
    for y in range(H):
        t = min(1.0, max(0.0, (y - y0) / (y1 - y0)))
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if a <= t <= b:
                k = (t - a) / (b - a)
                gd.line([0, y, W, y], fill=tuple(int(ca[i] + (cb[i] - ca[i]) * k) for i in range(3)) + (255,))
                break
    img.paste(grad, (0, 0), fill)
    # 오른쪽으로 기울이기
    slant = 0.22
    extra = int(H * slant)
    img = img.transform((W + extra, H), Image.AFFINE, (1, slant, -extra, 0, 1, 0), Image.BICUBIC)
    img.resize(((W + extra) // SS, H // SS), Image.LANCZOS).save(os.path.join(OUT, name))


GRAY = (200, 205, 225)
PINK = (255, 107, 91)
GREEN_T = (120, 230, 150)

STAGE_INTRO = {
    1: '게이트를 쏘고 골라 병사를 불려라!',
    2: '새 적: 돌진형 · 위험한 게이트',
    3: '새 적: 원거리형 · 연속 게이트',
    4: '새 적: 방패병 · 단단하다!',
    5: '새 적: 폭탄병 · 멀리서 터뜨려라',
    6: '새 적: 분열병 · 악마 보스',
}


def make_texts():
    # 타이틀
    logo_png('t_title.png', 'WAR BUSTERS', 92)
    text_png('t_sub.png', [('병사를 모으고, 합체하고, 다리를 돌파하라!', CREAM)], 24, stroke=2)
    text_png('t_start.png', [('게임 시작', CREAM)], 24, 2)
    text_png('t_menu_select.png', [('스테이지 선택', CREAM)], 24, 2)
    text_png('t_menu_upgrade.png', [('업그레이드', CREAM)], 24, 2)
    text_png('t_menu_quit.png', [('게임 종료', CREAM)], 24, 2)
    text_png('t_next_stage.png', [('이어서 할 스테이지', GRAY)], 20, 2)
    text_png('t_help.png', [('이동: ← → / A D / 드래그 · 사격은 자동 · M: 소리 켜기/끄기', GRAY)], 15, 2)
    text_png('t_reset.png', [('R : 저장 데이터 초기화', PINK)], 16, 2)
    text_png('t_reset_confirm.png', [('한 번 더 누르면 모두 지워집니다!', YELLOW)], 17, 2)
    text_png('t_reset_done.png', [('초기화했습니다', GREEN_T)], 17, 2)
    text_png('t_muted.png', [('음소거', PINK)], 15, 2, 2)
    # 스테이지 선택
    text_png('t_h_select.png', [('스테이지 선택', YELLOW)], 40, stroke=3)
    text_png('t_back.png', [('뒤로 (ESC)', CREAM)], 22, 2)
    text_png('t_locked.png', [('잠김', PINK)], 17, 2, 2)
    text_png('t_cleared_mark.png', [('클리어', GREEN_T)], 17, 2, 2)
    for n, msg in STAGE_INTRO.items():
        text_png('t_intro_%d.png' % n, [('STAGE %d' % n, YELLOW), (msg, CREAM)], 26, stroke=3)
    # 플레이
    text_png('t_stage.png', [('스테이지', CREAM)], 20)
    text_png('t_merge_mg.png', [('합체! 기관총병', (110, 240, 215))], 38, stroke=3)
    text_png('t_merge_robot.png', [('로봇 출격!', (255, 120, 150))], 46, stroke=3)
    text_png('t_merge_help.png', [('50명 = 기관총병 1명 · 2500명 = 레이저 로봇 1대', GRAY)], 19, stroke=2)
    text_png('t_boss.png', [('보스 등장!', PINK)], 44, stroke=3)
    text_png('t_boss_final.png', [('최종 보스 등장!', PINK)], 44, stroke=3)
    text_png('t_phase2.png', [('PHASE 2', (255, 90, 150)), ('다리가 길어진다!', CREAM)], 46, stroke=3)
    text_png('t_warn_hell.png', [('지옥불! 초록 칸으로 피하세요', YELLOW)], 28, stroke=3)
    text_png('t_warn_wall.png', [('탄막 벽! 틈을 따라 가세요', YELLOW)], 28, stroke=3)
    text_png('t_rage.png', [('보스가 분노했다!', PINK)], 32, stroke=3)
    text_png('t_warn_slam.png', [('내려찍기! 피하세요', YELLOW)], 24, stroke=3)
    text_png('t_warn_fan.png', [('탄막 공격!', YELLOW)], 24, stroke=3)
    text_png('t_warn_summon.png', [('졸개 소환!', YELLOW)], 24, stroke=3)
    # 일시정지
    text_png('t_pause.png', [('일시정지', CREAM)], 48, stroke=3)
    text_png('t_pause_help.png', [('R : 계속하기 · ESC : 타이틀로 · M : 소리', GRAY)], 17)
    text_png('t_resume.png', [('계속하기', CREAM)], 24, 2)
    text_png('t_restart.png', [('처음부터 다시', CREAM)], 24, 2)
    text_png('t_totitle.png', [('타이틀로', CREAM)], 24, 2)
    # 결과
    text_png('t_gameover.png', [('게임 오버', PINK)], 64, stroke=3)
    text_png('t_clear.png', [('스테이지 클리어!', YELLOW)], 52, stroke=3)
    text_png('t_allclear.png', [('게임 클리어!', YELLOW)], 60, stroke=3)
    text_png('t_next.png', [('바로 다음 스테이지', CREAM)], 24, 2)
    text_png('t_up_and_next.png', [('업그레이드 하러 가기', CREAM)], 24, 2)
    text_png('t_retry.png', [('다시 도전', CREAM)], 24, 2)
    text_png('t_ending.png', [('엔딩 보기', CREAM)], 24, 2)
    text_png('t_new_record.png', [('최고 병사 수 신기록!', GREEN_T)], 24, stroke=2)
    text_png('t_label_soldier.png', [('남은 병사', CREAM)], 20)
    text_png('t_label_peak.png', [('최대 병사', CREAM)], 20)
    text_png('t_label_kills.png', [('처치한 적', CREAM)], 20)
    text_png('t_label_coin.png', [('획득 코인', CREAM)], 20)
    text_png('t_label_best.png', [('최고 병사', CREAM)], 18, 4)
    text_png('t_label_cleared.png', [('클리어', CREAM)], 18, 4)
    text_png('t_label_coins_have.png', [('보유 코인', GRAY)], 18, 4)
    # 업그레이드
    text_png('t_h_upgrade.png', [('업그레이드', YELLOW)], 42, stroke=3)
    text_png('t_up_start.png', [('시작 병사 +5', CREAM)], 24, 2, 2)
    text_png('t_up_fire.png', [('발사 속도 +10%', CREAM)], 24, 2, 2)
    text_png('t_up_power.png', [('공격력 +20%', CREAM)], 24, 2, 2)
    text_png('t_up_help.png', [('Enter·클릭 또는 1·2·3 : 구매 · ESC : 타이틀', GRAY)], 15, 2)
    text_png('t_go_next.png', [('다음 스테이지 출발', YELLOW)], 24, 2)
    text_png('t_label_cost.png', [('비용', GRAY)], 20)
    text_png('t_maxlv.png', [('최대 레벨', YELLOW)], 20)
    # 엔딩
    logo_png('t_ending_msg.png', 'WAR BUSTERS', 52)
    text_png('t_press_enter.png', [('Enter : 타이틀로', CREAM)], 24, stroke=3)


# ---------------------------------------------------------------- 버튼 / 상자 / 기관총탄
def make_ui():
    for name, fill, edge, width in (('btn.png', (30, 38, 72, 235), (110, 125, 180, 255), 2),
                                    ('btn_sel.png', (52, 84, 170, 245), YELLOW + (255,), 3)):
        img = canvas(320, 64)
        d = ImageDraw.Draw(img)
        rect(d, 2, 2, 318, 62, fill, 16, edge, width)
        finish(img, name)
    for name, fill in (('pip_on.png', YELLOW), ('pip_off.png', (70, 78, 110))):
        img = canvas(30, 18)
        d = ImageDraw.Draw(img)
        rect(d, 1, 1, 29, 17, fill, 5, NAVY, 2)
        finish(img, name)
    img = canvas(28, 28)
    d = ImageDraw.Draw(img)
    d.polygon([(x * SS, y * SS) for x, y in ((3, 10), (13, 10), (13, 3), (26, 14), (13, 25), (13, 18), (3, 18))],
              fill=YELLOW, outline=NAVY)
    finish(img, 'arrow.png')


def make_items():
    img = canvas(10, 20)
    d = ImageDraw.Draw(img)
    rect(d, 2, 1, 8, 19, (150, 255, 235), 3, (20, 150, 130), 1)
    finish(img, 'bullet_mg.png')

    img = canvas(110, 110)                                   # 보급 상자
    d = ImageDraw.Draw(img)
    rect(d, 2, 2, 108, 108, (150, 100, 55), 14, NAVY, 3)
    rect(d, 11, 11, 99, 99, (52, 96, 170), 9, NAVY, 2)
    for x, y in ((10, 10), (100, 10), (10, 100), (100, 100)):
        circ(d, x, y, 4, YELLOW, NAVY, 1)
    finish(img, 'crate.png')


# ---------------------------------------------------------------- 숫자 비트맵 폰트
GLYPHS = '0123456789+\u2212\u00d7\u00f7/:%'   # 0-9 + − × ÷ / : %
GW, GH = 40, 56


def make_digits():
    """pico2d의 Font.draw는 호출할 때마다 텍스처를 만들어 메모리가 새므로,
    숫자는 미리 만든 글자 시트(digits_*.png)를 clip_draw로 그린다."""
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 44)
    for name, col in (('white', (255, 255, 255)), ('yellow', YELLOW), ('navy', NAVY), ('red', CORAL)):
        img = Image.new('RGBA', (GW * len(GLYPHS), GH), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for i, ch in enumerate(GLYPHS):
            w = d.textlength(ch, font=f)
            d.text((i * GW + (GW - w) / 2, 2), ch, font=f, fill=col + (255,))
        img.save(os.path.join(OUT, f'digits_{name}.png'))


def make_fx():
    for name, col in (('red', RED), ('blue', BLUE), ('white', (255, 255, 255))):
        img = canvas(64, 64)
        d = ImageDraw.Draw(img)
        d.ellipse([4 * SS, 4 * SS, 60 * SS, 60 * SS], outline=col + (255,), width=6 * SS)
        for k in range(8):
            a = k * math.pi / 4
            circ(d, 32 + 20 * math.cos(a), 32 + 20 * math.sin(a), 4, col + (255,))
        finish(img, f'fx_pop_{name}.png')


if __name__ == '__main__':
    make_soldiers()
    make_robot()
    make_grunt()
    make_charger()
    make_shooter()
    make_shield()
    make_bomber()
    make_splitter()
    make_bosses()
    make_ui()
    make_items()
    make_misc()
    make_bridge()
    make_texts()
    make_digits()
    make_fx()
    print('assets done:', len(os.listdir(OUT)))
