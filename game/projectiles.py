"""Acid spray and robot laser projectiles."""

from __future__ import annotations

import random

import pygame

from level import Level


class AcidGlob:
    def __init__(self, position: pygame.Vector2, velocity: pygame.Vector2) -> None:
        self.position = position.copy()
        self.velocity = velocity.copy()
        self.life = 1.35
        self.alive = True
        self.radius = random.randint(4, 7)
        self.trail: list[pygame.Vector2] = []

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(
            round(self.position.x - self.radius),
            round(self.position.y - self.radius),
            self.radius * 2,
            self.radius * 2,
        )

    def update(self, dt: float, level: Level) -> None:
        self.life -= dt
        if self.life <= 0:
            self.alive = False
            return
        self.trail.append(self.position.copy())
        self.trail = self.trail[-6:]
        previous = self.position.copy()
        self.velocity.y += 380 * dt
        self.position += self.velocity * dt
        line = (previous.x, previous.y, self.position.x, self.position.y)
        if any(solid.clipline(line) for solid in level.solids):
            self.alive = False

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        for index, point in enumerate(self.trail):
            radius = max(1, round(self.radius * (index + 1) / len(self.trail)))
            pygame.draw.circle(
                surface,
                (76, 180, 65),
                point - camera,
                radius,
            )
        center = self.position - camera
        pygame.draw.circle(surface, (166, 255, 77), center, self.radius)
        pygame.draw.circle(
            surface,
            (225, 255, 145),
            center - pygame.Vector2(1, 2),
            max(1, self.radius // 3),
        )


class Laser:
    def __init__(
        self, position: pygame.Vector2, direction: pygame.Vector2
    ) -> None:
        self.position = position.copy()
        self.previous = position.copy()
        self.velocity = direction.normalize() * 800
        self.life = 1.8
        self.alive = True

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(
            round(self.position.x - 5), round(self.position.y - 3), 10, 6
        )

    def update(self, dt: float, level: Level) -> None:
        self.life -= dt
        if self.life <= 0:
            self.alive = False
            return
        self.previous = self.position.copy()
        self.position += self.velocity * dt
        line = (
            self.previous.x,
            self.previous.y,
            self.position.x,
            self.position.y,
        )
        if any(solid.clipline(line) for solid in level.solids):
            self.alive = False

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        start = self.previous - camera
        end = self.position - camera
        pygame.draw.line(surface, (255, 65, 75), start, end, 7)
        pygame.draw.line(surface, (255, 225, 225), start, end, 2)


def create_acid_spray(
    position: pygame.Vector2, aim: pygame.Vector2
) -> list[AcidGlob]:
    rng = random.Random()
    direction = aim if aim.length_squared() else pygame.Vector2(1, 0)
    direction = direction.normalize()
    return [
        AcidGlob(
            position,
            pygame.Vector2(
                * (direction.rotate(rng.uniform(-18, 18)) * rng.uniform(320, 470))
            ),
        )
        for _ in range(12)
    ]
