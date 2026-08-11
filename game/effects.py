"""Lightweight procedural effects."""

from __future__ import annotations

from dataclasses import dataclass
import math
import random

import pygame


@dataclass
class Particle:
    position: pygame.Vector2
    velocity: pygame.Vector2
    life: float
    color: tuple[int, int, int]
    radius: float


class Explosion:
    def __init__(
        self, position: pygame.Vector2, frames: list[pygame.Surface]
    ) -> None:
        self.position = position.copy()
        self.frames = frames
        self.age = 0.0
        rng = random.Random(round(position.x * 13 + position.y))
        self.particles: list[Particle] = []
        colors = [(255, 225, 104), (255, 139, 67), (235, 75, 81)]
        for index in range(28):
            angle = math.tau * index / 28 + rng.uniform(-0.15, 0.15)
            speed = rng.uniform(95, 310)
            self.particles.append(
                Particle(
                    position.copy(),
                    pygame.Vector2(math.cos(angle), math.sin(angle)) * speed,
                    rng.uniform(0.35, 0.75),
                    rng.choice(colors),
                    rng.uniform(3, 8),
                )
            )

    @property
    def alive(self) -> bool:
        return bool(self.particles) or self.age < len(self.frames) * 0.045

    def update(self, dt: float) -> None:
        self.age += dt
        for particle in self.particles:
            particle.life -= dt
            particle.velocity.y += 500 * dt
            particle.position += particle.velocity * dt
            particle.radius = max(0, particle.radius - 5 * dt)
        self.particles = [particle for particle in self.particles if particle.life > 0]

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        frame_index = int(self.age / 0.045)
        if frame_index < len(self.frames):
            image = self.frames[frame_index]
            destination = image.get_rect(center=self.position - camera)
            surface.blit(image, destination)
        for particle in self.particles:
            position = particle.position - camera
            pygame.draw.circle(
                surface,
                particle.color,
                (round(position.x), round(position.y)),
                max(1, round(particle.radius)),
            )
