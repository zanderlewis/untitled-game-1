"""Load and prepare assets extracted from the PenguinMod project."""

from __future__ import annotations

from pathlib import Path

import pygame


ROOT = Path(__file__).resolve().parent
ASSET_ROOT = ROOT / "assets"


def load_image(relative: str) -> pygame.Surface:
    return pygame.image.load(ASSET_ROOT / relative).convert_alpha()


def fit_image(image: pygame.Surface, box: tuple[int, int]) -> pygame.Surface:
    scale = min(box[0] / image.get_width(), box[1] / image.get_height())
    size = (
        max(1, round(image.get_width() * scale)),
        max(1, round(image.get_height() * scale)),
    )
    return pygame.transform.smoothscale(image, size)


class AssetBank:
    def __init__(self) -> None:
        self.player = {
            "idle": load_image("pinky/01_stand_1.png"),
            "walk": [
                load_image(f"pinky/{index:02d}_walk_{index - 1}.png")
                for index in range(2, 6)
            ],
            "jump": load_image("pinky/06_jump_1.png"),
            "fall": load_image("pinky/07_fall_1.png"),
            "sleep": load_image("pinky/08_sleep_1.png"),
            "attack": load_image("pinky/09_shoot_1.png"),
        }
        self.robot = {
            "walk": [
                fit_image(load_image("robot/00_walk1.png"), (92, 70)),
                fit_image(load_image("robot/01_walk2.png"), (92, 70)),
            ],
            "idle": fit_image(load_image("robot/02_idle.png"), (84, 70)),
            "attack": [
                fit_image(load_image("robot/03_shoot1.png"), (96, 70)),
                fit_image(load_image("robot/04_shoot2.png"), (96, 70)),
            ],
        }
        self.explosion = [
            fit_image(load_image(path), (150, 150))
            for path in (
                "explode/00_pixil-gif-drawing_1.png",
                "explode/01_pixil-gif-drawing_1_2.png",
                "explode/02_pixil-gif-drawing_1_3.png",
                "explode/03_pixil-gif-drawing_1_4.png",
                "explode/04_pixil-gif-drawing_1_5.png",
                "explode/05_pixil-gif-drawing_1_6.png",
                "explode/06_pixil-gif-drawing_1_7.png",
                "explode/07_pixil-gif-drawing_1_8.png",
                "explode/08_pixil-gif-drawing_1_9.png",
                "explode/09_pixil-gif-drawing_1_11.png",
                "explode/10_pixil-gif-drawing_1_12.png",
            )
        ]
        self.factory_background = pygame.transform.smoothscale(
            load_image("level/03_1470040e-86e9-4af9-9920-23e185619065.jpg"),
            (960, 640),
        )
        self.level_art = load_image("level/00_costume1.png")
        self.platform_tile = load_image("level/01_pixil-frame-0_9.png")

        self.sounds: dict[str, pygame.mixer.Sound] = {}
        if pygame.mixer.get_init():
            for name, relative in {
                "jump": "pinky/01_boing_4.wav",
                "land": "pinky/02_water_drop.wav",
                "acid": "pinky/02_water_drop.wav",
                "enemy": "robot/00_squawk.wav",
                "laser": "robot/01_shotgun_1.wav",
                "explosion": "explode/00_gunshot_2.wav",
            }.items():
                try:
                    sound = pygame.mixer.Sound(ASSET_ROOT / relative)
                    sound.set_volume(0.35 if name != "explosion" else 0.22)
                    self.sounds[name] = sound
                except pygame.error:
                    pass

    def play(self, name: str) -> None:
        sound = self.sounds.get(name)
        if sound:
            sound.play()

    def start_music(self) -> None:
        if not pygame.mixer.get_init():
            return
        try:
            pygame.mixer.music.load(ASSET_ROOT / "stage/00_factory_flp.mp3")
            pygame.mixer.music.set_volume(0.24)
            pygame.mixer.music.play(-1)
        except pygame.error:
            pass
