"""게임 이미지 리소스를 코드로 생성하는 스크립트 (PIL 사용).

실행:  python tools/make_assets.py
결과:  assets/*.png
- 4배 크게 그린 뒤 줄여서(슈퍼샘플링) 가장자리를 부드럽게 만든다.
- 한글 문구는 pico2d 폰트가 한글을 못 그리므로 PNG 이미지로 미리 만들어 둔다.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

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
    """무기 단계별 병사: soldier(권총) / soldier_mg(기관총) / soldier_cannon(전차포)."""
    S = 40
    swing = [-4, 0, 4, 0]
    for tier, name in ((1, 'soldier.png'), (2, 'soldier_mg.png'), (3, 'soldier_cannon.png')):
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
            elif tier == 2:
                teal, teal_d = (38, 190, 170), (16, 100, 95)
                circ(d, cx - 13, cy + step, 4.5, teal_d)
                circ(d, cx + 13, cy - step, 4.5, teal_d)
                circ(d, cx, cy, 13, teal, NAVY, 2)
                circ(d, cx, cy + 1, 7, (150, 240, 220), NAVY, 1)
                for gx in (-6, 6):                       # 쌍열 기관총
                    rect(d, cx + gx - 2.5, cy - 20, cx + gx + 2.5, cy - 3, NAVY, 1)
                    rect(d, cx + gx - 1, cy - 19, cx + gx + 1, cy - 12, (190, 200, 215))
                muzzle = [(cx - 6, cy - 20), (cx + 6, cy - 20)]
            else:
                gold = (255, 196, 50)
                for tx in (-12, 12):                     # 무한궤도
                    rect(d, cx + tx - 3.5, cy - 8, cx + tx + 3.5, cy + 12, NAVY, 3)
                    for k in range(4):
                        ty = cy - 5 + k * 5 + (f % 2) * 2.5
                        d.line([(cx + tx - 2) * SS, ty * SS, (cx + tx + 2) * SS, ty * SS],
                               fill=(150, 156, 180), width=SS)
                rect(d, cx - 10, cy - 8, cx + 10, cy + 12, gold, 5, NAVY, 2)      # 차체
                circ(d, cx, cy + 3, 6.5, (255, 232, 140), NAVY, 2)                # 포탑
                rect(d, cx - 3.5, cy - 20, cx + 3.5, cy - 1, NAVY, 1)             # 포신
                rect(d, cx - 1.5, cy - 18, cx + 1.5, cy - 4, (255, 120, 60))
                muzzle = [(cx, cy - 20)]
            if f == 4:
                for mx, my in muzzle:
                    draw_flash(d, mx, max(6, my - 1), 7 if tier == 3 else 5.5)
        finish(img, name)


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


# ---------------------------------------------------------------- 보스 (2프레임)
def make_bosses():
    make_boss('boss.png', CORAL, (255, 140, 120), RED_D)
    make_boss('boss_green.png', (86, 176, 96), (136, 214, 138), (34, 96, 50))
    make_boss('boss_blue.png', (92, 118, 214), (140, 166, 240), (40, 56, 130))
    make_boss('boss_final.png', (112, 60, 140), (158, 98, 188), (60, 20, 80), crown=True)


def make_boss(name, main, inner, spike, crown=False):
    S = 220
    img = canvas(S * 2, S)
    d = ImageDraw.Draw(img)
    for f in range(2):
        ox = f * S
        cx, cy = ox + S / 2, S / 2
        # 등 가시
        for k in range(8):
            a = math.radians(k * 45 + 22)
            r0, r1 = 88, 106 + (4 if f else 0)
            p1 = (cx + r0 * math.cos(a - 0.22), cy + r0 * math.sin(a - 0.22))
            p2 = (cx + r1 * math.cos(a), cy + r1 * math.sin(a))
            p3 = (cx + r0 * math.cos(a + 0.22), cy + r0 * math.sin(a + 0.22))
            d.polygon([(x * SS, y * SS) for x, y in (p1, p2, p3)], fill=spike, outline=NAVY)
        circ(d, cx, cy, 92, main, NAVY, 4)
        circ(d, cx, cy + 8, 70, inner)
        # 눈
        for sx in (-1, 1):
            circ(d, cx + sx * 34, cy - 22, 19, 'white', NAVY, 3)
            circ(d, cx + sx * 34, cy - 18, 9, NAVY)
            d.line([(cx + sx * 56) * SS, (cy - 52) * SS, (cx + sx * 12) * SS, (cy - 36) * SS],
                   fill=NAVY, width=7 * SS)
        # 입
        if f == 0:
            rect(d, cx - 36, cy + 28, cx + 36, cy + 52, NAVY, 10)
            for t in range(-3, 4):
                d.polygon([(cx + t * 10 - 5) * SS, (cy + 28) * SS, (cx + t * 10 + 5) * SS, (cy + 28) * SS,
                           (cx + t * 10) * SS, (cy + 40) * SS], fill='white')
        else:
            rect(d, cx - 40, cy + 24, cx + 40, cy + 66, NAVY, 14)
            circ(d, cx, cy + 56, 14, RED)
            for t in range(-3, 4):
                d.polygon([(cx + t * 11 - 5) * SS, (cy + 24) * SS, (cx + t * 11 + 5) * SS, (cy + 24) * SS,
                           (cx + t * 11) * SS, (cy + 38) * SS], fill='white')
        if crown:                       # 최종 보스: 왕관
            pts = [(-46, -66), (-52, -104), (-26, -84), (0, -110), (26, -84), (52, -104), (46, -66)]
            d.polygon([((cx + x) * SS, (cy + y) * SS) for x, y in pts], fill=YELLOW, outline=NAVY)
            for gx in (-24, 0, 24):
                circ(d, cx + gx, cy - 74, 5, RED, NAVY, 1)
    finish(img, name)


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
                                 ('gate_red.png', (255, 190, 180), (250, 150, 140), (150, 50, 50))):
        W, H = 170, 110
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
    img = canvas(540, 60)
    d = ImageDraw.Draw(img)
    rect(d, 0, -30, 540, 60, (21, 25, 46, 215), 30)
    finish(img, 'hud_bar.png')

    # 단색 1x1 (HP 바 / 검은 반투명 막)
    for name, col in (('px_white.png', (255, 255, 255, 255)), ('px_black.png', (0, 0, 0, 255)),
                      ('px_red.png', CORAL + (255,)), ('px_green.png', (90, 220, 120, 255))):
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
    W, H = 540, 900
    img = Image.new('RGBA', (W * SS, H * SS), sea + (255,))
    d = ImageDraw.Draw(img)
    # 바다 물결 (900px 타일이 이음새 없이 이어짐)
    rnd = random.Random(7)
    for k in range(60):
        y = (k * 150 // 4 + rnd.randint(0, 30)) % H
        x = rnd.choice([rnd.randint(5, 40), rnd.randint(470, 505)])
        d.line([x * SS, y * SS, (x + 26) * SS, y * SS], fill=wave + (255,), width=3 * SS)
    # 다리 상판
    L, R = 90, 450
    rect(d, L, 0, R, H, road)
    for y in range(0, H, 60):            # 널빤지 이음선
        d.line([L * SS, y * SS, R * SS, y * SS], fill=line + (255,), width=2 * SS)
    # 난간
    rect(d, L - 12, 0, L, H, rail)
    rect(d, R, 0, R + 12, H, rail)
    for y in range(0, H, 90):            # 난간 기둥
        rect(d, L - 16, y + 8, L + 2, y + 26, post)
        rect(d, R - 2, y + 8, R + 16, y + 26, post)
        if lamp and y % 180 == 0:        # 밤: 가로등 불빛
            for lx in (L - 7, R + 7):
                circ(d, lx, y + 17, 6, lamp)
    # 중앙선 (주기 180px)
    for y in range(0, H, 180):
        rect(d, 266, y + 20, 274, y + 100, center)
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


GRAY = (200, 205, 225)
PINK = (255, 107, 91)
GREEN_T = (120, 230, 150)

STAGE_INTRO = {
    1: '게이트를 골라 병사를 불려라!',
    2: '새 적: 돌진형 · 위험한 게이트',
    3: '새 적: 원거리형 · 연속 게이트',
    4: '새 적: 방패병 · 단단하다!',
    5: '새 적: 폭탄병 · 멀리서 터뜨려라',
    6: '새 적: 분열병 · 최종 보스',
}


def make_texts():
    # 타이틀
    text_png('t_title.png', [('광고에서 본 그 게임,', CREAM), ('진짜임.', YELLOW)], 46, stroke=3)
    text_png('t_sub.png', [('설치하면 다른 게임이 나오던 그 광고,', GRAY),
                           ('이번엔 진짜로 끝까지 플레이할 수 있습니다', GRAY)], 20)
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
    text_png('t_w_pistol.png', [('권총', GRAY)], 22, 2)
    text_png('t_w_mg.png', [('기관총', (110, 240, 215))], 22, 2)
    text_png('t_w_cannon.png', [('전차포', YELLOW)], 22, 2)
    text_png('t_get_mg.png', [('무기 진화! 기관총', (110, 240, 215))], 36, stroke=3)
    text_png('t_get_cannon.png', [('무기 진화! 전차포', YELLOW)], 36, stroke=3)
    text_png('t_boss.png', [('보스 등장!', PINK)], 44, stroke=3)
    text_png('t_boss_final.png', [('최종 보스 등장!', PINK)], 44, stroke=3)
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
    text_png('t_up_power.png', [('총알 공격력 +20%', CREAM)], 24, 2, 2)
    text_png('t_up_help.png', [('Enter·클릭 또는 1·2·3 : 구매 · ESC : 타이틀', GRAY)], 15, 2)
    text_png('t_go_next.png', [('다음 스테이지 출발', YELLOW)], 24, 2)
    text_png('t_label_cost.png', [('비용', GRAY)], 20)
    text_png('t_maxlv.png', [('최대 레벨', YELLOW)], 20)
    # 엔딩
    text_png('t_ending_msg.png', [('광고에서 본 그 게임,', CREAM), ('진짜였습니다.', YELLOW)], 34, stroke=3)
    text_png('t_press_enter.png', [('Enter : 타이틀로', CREAM)], 24, stroke=3)


# ---------------------------------------------------------------- 버튼 / 상자 / 새 탄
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


def make_weapon_items():
    img = canvas(10, 20)
    d = ImageDraw.Draw(img)
    rect(d, 2, 1, 8, 19, (150, 255, 235), 3, (20, 150, 130), 1)
    finish(img, 'bullet_mg.png')

    img = canvas(20, 26)
    d = ImageDraw.Draw(img)
    rect(d, 3, 8, 17, 24, (255, 180, 40), 4, NAVY, 2)
    circ(d, 10, 9, 7, (255, 225, 110), NAVY, 2)
    finish(img, 'shell.png')

    for name, color, tier in (('crate_mg.png', (38, 170, 155), 2), ('crate_cannon.png', (215, 150, 35), 3)):
        img = canvas(96, 96)
        d = ImageDraw.Draw(img)
        rect(d, 2, 2, 94, 94, (150, 100, 55), 12, NAVY, 3)
        rect(d, 10, 10, 86, 86, color, 8, NAVY, 2)
        for x, y in ((9, 9), (87, 9), (9, 87), (87, 87)):
            circ(d, x, y, 3.5, YELLOW, NAVY, 1)
        # 상자 아래쪽의 무기 그림 (위쪽은 남은 타격 수가 표시된다)
        if tier == 2:
            for gx in (36, 60):
                rect(d, gx - 5, 18, gx + 5, 44, NAVY, 2)
                rect(d, gx - 2, 22, gx + 2, 34, (200, 215, 230))
        else:
            rect(d, 41, 14, 55, 42, NAVY, 2)
            rect(d, 45, 18, 51, 36, YELLOW)
            circ(d, 48, 42, 10, NAVY)
        finish(img, name)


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
    make_grunt()
    make_charger()
    make_shooter()
    make_shield()
    make_bomber()
    make_splitter()
    make_bosses()
    make_ui()
    make_weapon_items()
    make_misc()
    make_bridge()
    make_texts()
    make_digits()
    make_fx()
    print('assets done:', len(os.listdir(OUT)))
