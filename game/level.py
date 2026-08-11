"""Level geometry and rendering."""

from __future__ import annotations

import json
from pathlib import Path

import pygame

from assets import AssetBank
from settings import DIRT, GRASS, PLATFORM_EDGE


class Level:
    """A small hand-authored level built from axis-aligned solid rectangles."""

    def __init__(self, assets: AssetBank, path: Path | None = None) -> None:
        self.platform_tile = assets.platform_tile
        self.path = path or Path(__file__).resolve().parent / "levels" / "default.json"
        self.spawn = pygame.Vector2()
        self.enemy_spawns: list[pygame.Vector2] = []
        self.solids: list[pygame.Rect] = []
        self.load()

    def load(self) -> None:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.spawn = pygame.Vector2(data["player_spawn"])
        self.enemy_spawns = [
            pygame.Vector2(position) for position in data.get("enemy_spawns", [])
        ]
        self.solids = [pygame.Rect(values) for values in data.get("solids", [])]

    def save(self) -> None:
        data = {
            "version": 1,
            "player_spawn": [round(self.spawn.x), round(self.spawn.y)],
            "enemy_spawns": [
                [round(position.x), round(position.y)]
                for position in self.enemy_spawns
            ],
            "solids": [
                [solid.x, solid.y, solid.width, solid.height]
                for solid in self.solids
            ],
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        for solid in self.solids:
            screen_rect = solid.move(-round(camera.x), -round(camera.y))
            pygame.draw.rect(surface, DIRT, screen_rect, border_radius=5)
            old_clip = surface.get_clip()
            surface.set_clip(screen_rect)
            for x in range(screen_rect.left, screen_rect.right, 64):
                for y in range(screen_rect.top, screen_rect.bottom, 64):
                    surface.blit(self.platform_tile, (x, y))
            surface.set_clip(old_clip)
            top = pygame.Rect(screen_rect.x, screen_rect.y, screen_rect.width, 9)
            pygame.draw.rect(surface, GRASS, top, border_radius=5)
            pygame.draw.line(
                surface,
                PLATFORM_EDGE,
                (screen_rect.left + 6, screen_rect.top + 14),
                (screen_rect.right - 6, screen_rect.top + 14),
                2,
            )

    def colliders_for(self, rect: pygame.Rect) -> list[pygame.Rect]:
        """Return nearby solids; the level is small enough for a linear scan."""
        return [solid for solid in self.solids if solid.colliderect(rect)]
