"""상단 UI: 스테이지 / 부대 구성 / 코인 / 진행도 바."""
import assets
import config
import game_world
import save_data
import ui
import units


class Hud:
    def __init__(self, stage_no, boss_at):
        self.stage_no = stage_no
        self.boss_at = boss_at

    def update(self):
        pass

    def draw(self):
        W, H = config.W, config.H
        ui.draw_img('hud_bar.png', W / 2, H - 30)
        ui.draw_img('t_stage.png', 66, H - 28)
        ui.text(str(self.stage_no), 128, H - 28, 30, 'white')
        sq = game_world.player
        if sq:
            self.draw_units(sq.counts(), W / 2, H - 28)
        ui.draw_img('coin.png', W - 132, H - 28)
        ui.text(str(game_world.stats['coins']), W - 112, H - 28, 30, 'yellow', align='left')
        if game_world.boss is None:                  # 진행도 바 (보스까지 남은 거리)
            ratio = max(0.0, min(1.0, game_world.distance / self.boss_at))
            ui.draw_img('px_black.png', W / 2, H - 70, 640, 8, alpha=0.6)
            ui.draw_img('px_green.png', W / 2 - 320 + 320 * ratio, H - 70, max(1, 640 * ratio), 8)
        if save_data.game_state().muted:
            ui.draw_img('t_muted.png', W - 46, H - 76)

    def draw_units(self, counts, cx, y):
        """부대 구성: [일반] 수  [기관총병] 수  [로봇] 수"""
        for i, kind in enumerate((units.NORMAL, units.MG, units.ROBOT)):
            info = units.UNITS[kind]
            x = cx + (i - 1) * 150 - 26
            alpha = 1.0 if counts[kind] else 0.35
            image = assets.image(info['sheet'])
            image.opacify(alpha)
            image.clip_draw(0, 0, info['cell'], info['cell'], x, y, 40, 40)
            image.opacify(1.0)
            ui.text(str(counts[kind]), x + 28, y, 28, 'white', align='left', alpha=alpha)
