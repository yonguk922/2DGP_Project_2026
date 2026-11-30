"""상단 UI: 스테이지 / 무기 / 코인 / 진행도 바."""
import config
import game_world
import save_data
import ui
import weapons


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
            ui.draw_img(weapons.WEAPONS[sq.weapon]['name_img'], W / 2, H - 28)
        ui.draw_img('coin.png', W - 112, H - 28)
        ui.text(str(game_world.stats['coins']), W - 92, H - 28, 30, 'yellow', align='left')
        if game_world.boss is None:                  # 진행도 바 (보스까지 남은 거리)
            ratio = max(0.0, min(1.0, game_world.distance / self.boss_at))
            ui.draw_img('px_black.png', W / 2, H - 70, 360, 8, alpha=0.6)
            ui.draw_img('px_green.png', W / 2 - 180 + 180 * ratio, H - 70, max(1, 360 * ratio), 8)
        if save_data.data.get('muted'):
            ui.draw_img('t_muted.png', W - 46, H - 76)
