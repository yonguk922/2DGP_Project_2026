"""병사(일반 · 기관총병 · 로봇) 한 명: 대형 안의 위치, 달리기·사격 애니메이션.
(사망 애니메이션은 대형에서 빠진 뒤 fx.fallen 이 이어받아 보여 준다.)"""
import math
import random

import units

RUN, SHOOT = 'run', 'shoot'


class Soldier:
    def __init__(self, kind, slot_x=0.0, slot_y=0.0, spawn=True):
        self.kind = kind
        self.slot_x, self.slot_y = slot_x, slot_y       # 대형에서의 목표 위치(무리 중심 기준)
        # 새로 합류한 병사는 중심에서 튀어나와 제자리를 찾아간다
        self.ox, self.oy = (0.0, 0.0) if spawn else (slot_x, slot_y)
        self.pop_t = 0.25 if spawn else 0.0
        self.phase = random.random() * 4
        self.state = RUN
        self.shoot_t = 0.0

    def shoot(self, duration=0.1):
        self.state = SHOOT
        self.shoot_t = duration

    def update(self, dt, anim_fps):
        self.phase = (self.phase + anim_fps * dt) % 4
        k = min(1.0, dt * 14)
        self.ox += (self.slot_x - self.ox) * k
        self.oy += (self.slot_y - self.oy) * k
        self.pop_t = max(0.0, self.pop_t - dt)
        if self.state == SHOOT:
            self.shoot_t -= dt
            if self.shoot_t <= 0:
                self.state = RUN

    def frame(self):
        """스프라이트 시트의 칸 번호: 0~3 달리기, 4~5 사격."""
        if self.state == SHOOT:
            return 4 if self.shoot_t > 0.05 else 5
        return int(self.phase) % 4

    def draw(self, image, cx, cy, bounce=0.0):
        info = units.UNITS[self.kind]
        cell = info['cell']
        s = info['size'] * (1.0 + 1.0 * self.pop_t)
        y = cy + self.oy
        if bounce:
            y += 7 * abs(math.sin(bounce + self.slot_x * 0.1))
        image.clip_draw(self.frame() * cell, 0, cell, cell, cx + self.ox, y, s, s)
