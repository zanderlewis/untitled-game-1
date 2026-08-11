"""Player and enemy entities."""

from __future__ import annotations

import pygame
import random

from assets import AssetBank
from level import Level
from settings import (
    GRAVITY,
    JUMP_SPEED,
    PLAYER_ACCELERATION,
    PLAYER_FRICTION,
    PLAYER_SPEED,
    WALL_JUMP_X,
    WALL_SLIDE_SPEED,
    WHITE,
    PLAYER_SHOT_COOLDOWN,
    ENEMY_SHOT_COOLDOWN,
    ENEMY_SHOT_JITTER,
)


def approach(value: float, target: float, amount: float) -> float:
    if value < target:
        return min(value + amount, target)
    return max(value - amount, target)


class Actor:
    def __init__(self, position: pygame.Vector2, size: tuple[int, int]) -> None:
        self.position = position.copy()
        self.velocity = pygame.Vector2()
        self.size = size
        self.on_ground = False
        self.hit_wall = 0

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(round(self.position.x), round(self.position.y), *self.size)

    @property
    def center(self) -> pygame.Vector2:
        return pygame.Vector2(self.rect.center)

    def move_and_collide(self, level: Level, dt: float) -> None:
        self.hit_wall = 0
        self.position.x += self.velocity.x * dt
        rect = self.rect
        for solid in level.colliders_for(rect):
            if self.velocity.x > 0:
                rect.right = solid.left
                self.hit_wall = 1
            elif self.velocity.x < 0:
                rect.left = solid.right
                self.hit_wall = -1
            self.position.x = rect.x
            self.velocity.x = 0

        self.on_ground = False
        self.position.y += self.velocity.y * dt
        rect = self.rect
        for solid in level.colliders_for(rect):
            if self.velocity.y > 0:
                rect.bottom = solid.top
                self.on_ground = True
            elif self.velocity.y < 0:
                rect.top = solid.bottom
            self.position.y = rect.y
            self.velocity.y = 0

        if not self.on_ground:
            probe = self.rect.move(0, 2)
            self.on_ground = any(probe.colliderect(solid) for solid in level.solids)


class Player(Actor):
    def __init__(self, position: pygame.Vector2, assets: AssetBank) -> None:
        super().__init__(position, (38, 52))
        self.assets = assets
        self.facing = 1
        self.coyote_timer = 0.0
        self.jump_buffer = 0.0
        self.attack_timer = 0.0
        self.invulnerability = 0.0
        self.walk_time = 0.0
        self.stretch = pygame.Vector2(1, 1)
        self.previous_y_velocity = 0.0

    def queue_jump(self) -> None:
        self.jump_buffer = 0.12

    def attack(self) -> bool:
        if self.attack_timer <= 0:
            self.attack_timer = PLAYER_SHOT_COOLDOWN
            return True
        return False

    @property
    def attacking(self) -> bool:
        return self.attack_timer > 0.08

    @property
    def muzzle_position(self) -> pygame.Vector2:
        return self.center + pygame.Vector2(self.facing * 25, -8)

    def reset(self, position: pygame.Vector2) -> None:
        self.position = position.copy()
        self.velocity.update()
        self.coyote_timer = 0
        self.jump_buffer = 0
        self.invulnerability = 0.8

    def update(self, dt: float, keys: pygame.key.ScancodeWrapper, level: Level) -> None:
        was_on_ground = self.on_ground
        self.jump_buffer = max(0, self.jump_buffer - dt)
        self.attack_timer = max(0, self.attack_timer - dt)
        self.invulnerability = max(0, self.invulnerability - dt)

        direction = int(keys[pygame.K_RIGHT] or keys[pygame.K_d])
        direction -= int(keys[pygame.K_LEFT] or keys[pygame.K_a])
        crouching = bool(keys[pygame.K_DOWN] or keys[pygame.K_s])

        if direction:
            self.facing = direction
            target = direction * (PLAYER_SPEED * (0.45 if crouching else 1))
            self.velocity.x = approach(
                self.velocity.x, target, PLAYER_ACCELERATION * dt
            )
        else:
            self.velocity.x = approach(self.velocity.x, 0, PLAYER_FRICTION * dt)

        if self.on_ground:
            self.coyote_timer = 0.1
        else:
            self.coyote_timer = max(0, self.coyote_timer - dt)

        wall_direction = self._wall_direction(level)
        if self.jump_buffer > 0:
            if self.coyote_timer > 0:
                self.velocity.y = -JUMP_SPEED
                self.assets.play("jump")
                self.jump_buffer = 0
                self.coyote_timer = 0
                self.stretch.update(0.78, 1.24)
            elif wall_direction:
                self.velocity.x = -wall_direction * WALL_JUMP_X
                self.velocity.y = -JUMP_SPEED * 0.9
                self.assets.play("jump")
                self.facing = -wall_direction
                self.jump_buffer = 0

        self.previous_y_velocity = self.velocity.y
        self.velocity.y = min(self.velocity.y + GRAVITY * dt, 900)
        if wall_direction and self.velocity.y > WALL_SLIDE_SPEED and not self.on_ground:
            self.velocity.y = WALL_SLIDE_SPEED

        self.move_and_collide(level, dt)

        if self.on_ground and self.previous_y_velocity > 350:
            self.stretch.update(1.25, 0.72)
            if not was_on_ground:
                self.assets.play("land")
        self.stretch.x = approach(self.stretch.x, 1, 3.5 * dt)
        self.stretch.y = approach(self.stretch.y, 1, 3.5 * dt)
        self.walk_time += abs(self.velocity.x) * dt / 50

    def _wall_direction(self, level: Level) -> int:
        rect = self.rect
        if any(rect.move(2, 0).colliderect(solid) for solid in level.solids):
            return 1
        if any(rect.move(-2, 0).colliderect(solid) for solid in level.solids):
            return -1
        return 0

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        rect = self.rect
        if self.invulnerability > 0 and int(self.invulnerability * 14) % 2:
            return

        if self.attacking:
            image = self.assets.player["attack"]
        elif not self.on_ground:
            image = self.assets.player["jump" if self.velocity.y < 0 else "fall"]
        elif abs(self.velocity.x) > 25:
            frames = self.assets.player["walk"]
            image = frames[int(self.walk_time * 1.8) % len(frames)]
        else:
            image = self.assets.player["idle"]

        if self.facing < 0:
            image = pygame.transform.flip(image, True, False)
        size = (
            max(1, round(image.get_width() * self.stretch.x)),
            max(1, round(image.get_height() * self.stretch.y)),
        )
        image = pygame.transform.scale(image, size)
        destination = image.get_rect(
            midbottom=(rect.centerx - round(camera.x), rect.bottom - round(camera.y) + 4)
        )
        surface.blit(image, destination)

class RobotEnemy(Actor):
    def __init__(self, position: pygame.Vector2, assets: AssetBank) -> None:
        super().__init__(position, (42, 46))
        self.assets = assets
        self.spawn = position.copy()
        self.hp = 3
        self.facing = -1
        self.hurt_timer = 0.0
        self.attack_cooldown = 0.0
        self.shoot_cooldown = 0.5
        self.shoot_flash = 0.0
        self.pending_laser: tuple[pygame.Vector2, pygame.Vector2] | None = None
        self.walk_time = 0.0

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def take_hit(self) -> None:
        if self.hurt_timer <= 0:
            self.hp -= 1
            self.hurt_timer = 0.25
            self.assets.play("enemy")

    def update(self, dt: float, player: Player, level: Level) -> bool:
        self.hurt_timer = max(0, self.hurt_timer - dt)
        self.attack_cooldown = max(0, self.attack_cooldown - dt)
        self.shoot_cooldown = max(0, self.shoot_cooldown - dt)
        self.shoot_flash = max(0, self.shoot_flash - dt)

        delta = player.center - self.center
        if abs(delta.x) < 430:
            self.facing = 1 if delta.x > 0 else -1
            target_speed = self.facing * 105
        else:
            target_speed = 0
        intended_speed = target_speed if target_speed else self.velocity.x
        movement_direction = (intended_speed > 0) - (intended_speed < 0)
        if (
            self.on_ground
            and movement_direction
            and not self._ground_ahead(level, movement_direction)
        ):
            target_speed = 0
            self.velocity.x = 0
        self.velocity.x = approach(self.velocity.x, target_speed, 800 * dt)
        self.velocity.y = min(self.velocity.y + GRAVITY * dt, 850)
        self.move_and_collide(level, dt)
        self.walk_time += abs(self.velocity.x) * dt / 55

        if (
            abs(delta.x) < 620
            and abs(delta.y) < 150
            and self.shoot_cooldown <= 0
            and self._has_line_of_sight(player, level)
        ):
            direction = player.center - self.center
            if direction.length_squared():
                self.pending_laser = (self.center, direction.normalize() + pygame.Vector2(ENEMY_SHOT_JITTER * (0.5 - random.random()), ENEMY_SHOT_JITTER * (0.5 - random.random())))
                self.shoot_cooldown = ENEMY_SHOT_COOLDOWN
                self.shoot_flash = 0.2
                self.assets.play("laser")

        touched_player = self.rect.colliderect(player.rect)
        if touched_player and self.attack_cooldown <= 0:
            self.attack_cooldown = 0.8
            return True
        return False

    def take_pending_laser(
        self,
    ) -> tuple[pygame.Vector2, pygame.Vector2] | None:
        shot = self.pending_laser
        self.pending_laser = None
        return shot

    def _ground_ahead(self, level: Level, direction: int) -> bool:
        rect = self.rect
        probe_x = rect.right + 2 if direction > 0 else rect.left - 8
        probe = pygame.Rect(probe_x, rect.bottom + 1, 6, 14)
        return any(probe.colliderect(solid) for solid in level.solids)

    def _has_line_of_sight(self, player: Player, level: Level) -> bool:
        line = (self.center.x, self.center.y, player.center.x, player.center.y)
        return not any(solid.clipline(line) for solid in level.solids)

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        rect = self.rect.move(-round(camera.x), -round(camera.y))
        if self.shoot_flash > 0:
            frames = self.assets.robot["attack"]
            image = frames[int(self.shoot_flash * 16) % len(frames)]
        elif abs(self.velocity.x) > 12:
            frames = self.assets.robot["walk"]
            image = frames[int(self.walk_time * 2) % len(frames)]
        else:
            image = self.assets.robot["idle"]
        if self.facing < 0:
            image = pygame.transform.flip(image, True, False)
        if self.hurt_timer > 0 and int(self.hurt_timer * 30) % 2:
            flash = image.copy()
            flash.fill(WHITE, special_flags=pygame.BLEND_RGB_ADD)
            image = flash
        destination = image.get_rect(midbottom=(rect.centerx, rect.bottom + 6))
        surface.blit(image, destination)
