"""Arena controls observed on the normal/quick team pages and the quick result."""

from pathlib import Path

import numpy as np

from auto_game_unified.core.matcher import Match, find_template, load_template
from auto_game_unified.games.epic7.evidence.arena import REFERENCE_SIZE
from auto_game_unified.games.epic7.shared_text import read_fraction


class ArenaQuickControls:
    REGIONS = {
        "quick_text": (1160, 988, 225, 110),
        "normal_lightning": (1378, 987, 115, 116),
        "result_details": (685, 950, 240, 114),
        "result_ok": (1040, 950, 155, 114),
        "quick_victory": (665, 204, 617, 227),
        "npc_list_challenge": (860, 988, 208, 109),
    }

    def __init__(self, template_dir: Path):
        self.templates = {
            key: load_template(str(template_dir / f"arena_{key}.png"))
            for key in self.REGIONS
        }
        self.alternate_button = load_template(
            str(template_dir / "global" / "quick_battle_button.png")
        )

    def locate(self, screen: np.ndarray, key: str) -> Match | None:
        return find_template(
            screen, self.templates[key], 0.88,
            region=self.REGIONS[key], reference_size=REFERENCE_SIZE,
        )

    def available(self, screen: np.ndarray) -> tuple[Match, int, int] | None:
        button = self.locate(screen, "quick_text")
        if button is None:
            button = find_template(
                screen, self.alternate_button, 0.88,
                region=self.REGIONS["quick_text"], reference_size=REFERENCE_SIZE,
            )
            if button is None:
                return None
        # Normalized matching also recognizes a dimmed button. Require blue paint and white text.
        x, y = button.center
        dx = max(1, round(65 * screen.shape[1] / REFERENCE_SIZE[0]))
        dy = max(1, round(20 * screen.shape[0] / REFERENCE_SIZE[1]))
        patch = screen[y - dy:y + dy, x - dx:x + dx].astype(np.int16)
        blue = (patch[:, :, 2] - patch[:, :, 0] >= 22) & (patch[:, :, 2] >= 65)
        if blue.mean() < 0.35 or (patch.min(axis=2) >= 185).mean() < 0.10:
            return None
        # Left of the button, under 本日快速对战剩余次数. The flag fraction is inside the button.
        count = read_fraction(screen, (750, 1048, 161, 56), REFERENCE_SIZE)
        if count is None or count[0] == 0:
            return None
        return button, *count
