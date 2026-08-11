"""Standalone visual editor for levels/default.json."""

from __future__ import annotations

import os

import pygame

from assets import AssetBank
from editor import LevelEditor
from level import Level
from settings import FPS, HEIGHT, WIDTH, WORLD_HEIGHT, WORLD_WIDTH


class EditorApplication:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Untitled Game 1 — Level Editor")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.assets = AssetBank()
        self.level = Level(self.assets)
        self.editor = LevelEditor(self.level, enabled=True)
        self.camera = pygame.Vector2(
            self.level.spawn.x - WIDTH / 2,
            self.level.spawn.y - HEIGHT / 2,
        )
        self._clamp_camera()
        self.running = True
        self.max_frames = int(os.environ.get("EDITOR_MAX_FRAMES", "0"))
        self.frame_count = 0

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000, 1 / 30)
            self.handle_events()
            self.editor.update(dt, self.camera)
            self.draw()
            pygame.display.flip()
            self.frame_count += 1
            if self.max_frames and self.frame_count >= self.max_frames:
                self.running = False
        pygame.quit()

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.running = False
            else:
                self.editor.handle_event(event, self.camera)

    def draw(self) -> None:
        self._draw_background()
        self.level.draw(self.screen, self.camera)
        self._draw_spawn_previews()
        self.editor.draw(self.screen, self.camera)

    def _draw_background(self) -> None:
        image = self.assets.factory_background
        offset = -round(self.camera.x * 0.1) % image.get_width()
        y = -80 - round(self.camera.y * 0.04)
        for index in (-1, 0, 1):
            self.screen.blit(image, (offset + index * image.get_width(), y))
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((12, 24, 38, 82))
        self.screen.blit(shade, (0, 0))

    def _draw_spawn_previews(self) -> None:
        player_image = self.assets.player["idle"]
        player_position = self.level.spawn - self.camera
        player_rect = player_image.get_rect(
            midbottom=(player_position.x + 19, player_position.y + 56)
        )
        player_image = player_image.copy()
        player_image.set_alpha(185)
        self.screen.blit(player_image, player_rect)

        robot_image = self.assets.robot["idle"].copy()
        robot_image.set_alpha(185)
        for spawn in self.level.enemy_spawns:
            position = spawn - self.camera
            rectangle = robot_image.get_rect(
                midbottom=(position.x + 21, position.y + 52)
            )
            self.screen.blit(robot_image, rectangle)

    def _clamp_camera(self) -> None:
        self.camera.x = max(0, min(self.camera.x, WORLD_WIDTH - WIDTH))
        self.camera.y = max(0, min(self.camera.y, WORLD_HEIGHT - HEIGHT))


def main() -> None:
    EditorApplication().run()


if __name__ == "__main__":
    main()
