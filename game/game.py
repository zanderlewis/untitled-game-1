"""Main Pygame application."""

from __future__ import annotations

import os
import random

import pygame

from assets import AssetBank
from effects import Explosion
from entities import Player, RobotEnemy
from level import Level
from projectiles import AcidGlob, Laser, create_acid_spray
from settings import (
    DEBUG_MODE,
    FALL_DEATH_Y,
    FPS,
    HEIGHT as WINDOW_HEIGHT,
    INK,
    SKY_BOTTOM,
    SKY_TOP,
    TITLE,
    VIEW_HEIGHT as HEIGHT,
    VIEW_WIDTH as WIDTH,
    WHITE,
    WIDTH as WINDOW_WIDTH,
    WORLD_HEIGHT,
    WORLD_WIDTH,
)


class Camera:
    def __init__(self) -> None:
        self.position = pygame.Vector2()
        self.shake = 0.0

    def update(self, target: pygame.Vector2, dt: float) -> None:
        desired = target - pygame.Vector2(WIDTH / 2, HEIGHT * 0.58)
        desired.x = max(0, min(desired.x, WORLD_WIDTH - WIDTH))
        desired.y = max(0, min(desired.y, WORLD_HEIGHT - HEIGHT))
        self.position += (desired - self.position) * min(1, 6 * dt)
        self.shake = max(0, self.shake - dt)

    @property
    def draw_position(self) -> pygame.Vector2:
        if self.shake <= 0:
            return self.position
        strength = 6 * min(1, self.shake / 0.15)
        return self.position + pygame.Vector2(
            random.uniform(-strength, strength), random.uniform(-strength, strength)
        )


class Game:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.window = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.screen = pygame.Surface((WIDTH, HEIGHT)).convert()
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 30)
        self.debug_font = pygame.font.Font(None, 22)
        self.large_font = pygame.font.Font(None, 64)
        self.assets = AssetBank()
        self.assets.start_music()
        self.level = Level(self.assets)
        self.player = Player(self.level.spawn, self.assets)
        self.enemies = [
            RobotEnemy(spawn, self.assets) for spawn in self.level.enemy_spawns
        ]
        self.effects: list[Explosion] = []
        self.acid_globs: list[AcidGlob] = []
        self.lasers: list[Laser] = []
        self.camera = Camera()
        self.camera.update(self.player.center, 1.0)
        self.running = True
        self.paused = False
        self.debug = DEBUG_MODE
        self.score = 0
        self.lives = 3
        self.fall_count = 0
        self.last_fall_position: pygame.Vector2 | None = None
        self.help_timer = 4.0
        self.max_frames = int(os.environ.get("GAME_MAX_FRAMES", "0"))
        self.frame_count = 0

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000, 1 / 30)
            self.handle_events()
            if not self.paused:
                self.update(dt)
            self.draw()
            self._present()
            pygame.display.flip()
            self.frame_count += 1
            if self.max_frames and self.frame_count >= self.max_frames:
                self.running = False
        pygame.quit()

    def _present(self) -> None:
        """Scale the logical game view to the configured window resolution."""
        pygame.transform.scale(
            self.screen,
            (WINDOW_WIDTH, WINDOW_HEIGHT),
            self.window,
        )

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                continue

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                    self.player.queue_jump()
                elif event.key in (pygame.K_x, pygame.K_j):
                    if self.player.attack():
                        self.acid_globs.extend(
                            create_acid_spray(
                                self.player.muzzle_position, self.player.facing
                            )
                        )
                        self.assets.play("acid")
                elif event.key == pygame.K_r:
                    self.restart()
                elif event.key == pygame.K_p:
                    self.paused = not self.paused
                elif event.key == pygame.K_F3:
                    self.debug = not self.debug

    def restart(self) -> None:
        self.player.reset(self.level.spawn)
        self.enemies = [
            RobotEnemy(spawn, self.assets) for spawn in self.level.enemy_spawns
        ]
        self.effects.clear()
        self.acid_globs.clear()
        self.lasers.clear()
        self.score = 0
        self.lives = 3
        self.fall_count = 0
        self.last_fall_position = None
        self.camera.update(self.player.center, 1.0)

    def update(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        self.player.update(dt, keys, self.level)
        self.help_timer = max(0, self.help_timer - dt)

        for enemy in self.enemies:
            touched = enemy.update(dt, self.player, self.level)
            if touched and self.player.invulnerability <= 0:
                self.lives -= 1
                self.player.invulnerability = 1.2
                direction = -1 if enemy.center.x > self.player.center.x else 1
                self.player.velocity.update(direction * 360, -420)
                self.camera.shake = 0.12
            pending_laser = enemy.take_pending_laser()
            if pending_laser is not None:
                self.lasers.append(Laser(*pending_laser))

        for glob in self.acid_globs:
            glob.update(dt, self.level)
            if not glob.alive:
                continue
            for enemy in self.enemies:
                if enemy.alive and glob.rect.colliderect(enemy.rect):
                    enemy.take_hit()
                    enemy.velocity.x += self.player.facing * 90
                    glob.alive = False
                    break
        self.acid_globs = [glob for glob in self.acid_globs if glob.alive]

        for laser in self.lasers:
            laser.update(dt, self.level)
            if (
                laser.alive
                and laser.rect.colliderect(self.player.rect)
                and self.player.invulnerability <= 0
            ):
                self.lives -= 1
                self.player.invulnerability = 1.2
                direction = 1 if laser.velocity.x > 0 else -1
                self.player.velocity.update(direction * 300, -300)
                self.camera.shake = 0.14
                laser.alive = False
        self.lasers = [laser for laser in self.lasers if laser.alive]

        defeated = [
            enemy
            for enemy in self.enemies
            if not enemy.alive or self._enemy_fell_out(enemy)
        ]
        for enemy in defeated:
            self.effects.append(Explosion(enemy.center, self.assets.explosion))
            self.assets.play("explosion")
            self.score += 100
            self.camera.shake = 0.18
        self.enemies = [enemy for enemy in self.enemies if enemy not in defeated]

        for effect in self.effects:
            effect.update(dt)
        self.effects = [effect for effect in self.effects if effect.alive]

        if self._player_fell_out():
            self._handle_player_fall()
        elif self.lives <= 0:
            self.restart()

        self.camera.update(self.player.center, dt)

    def _player_fell_out(self) -> bool:
        """Return True once the full player hitbox has crossed the kill plane."""
        return self.player.rect.top > FALL_DEATH_Y

    def _handle_player_fall(self) -> None:
        self.last_fall_position = self.player.position.copy()
        self.fall_count += 1
        self.lives -= 1
        self.camera.shake = 0.2
        if self.lives <= 0:
            self.restart()
            return
        self.acid_globs.clear()
        self.lasers.clear()
        self.player.reset(self.level.spawn)
        self.camera.update(self.player.center, 1.0)
    
    def _enemy_fell_out(self, enemy: RobotEnemy) -> bool:
        """Return True once the full enemy hitbox has crossed the kill plane."""
        return enemy.rect.top > FALL_DEATH_Y

    def draw(self) -> None:
        camera = self.camera.draw_position
        self._draw_factory_background(camera)
        self.level.draw(self.screen, camera)

        for laser in self.lasers:
            laser.draw(self.screen, camera)
        for glob in self.acid_globs:
            glob.draw(self.screen, camera)
        for enemy in self.enemies:
            enemy.draw(self.screen, camera)
        self.player.draw(self.screen, camera)
        for effect in self.effects:
            effect.draw(self.screen, camera)

        self._draw_hud()
        self._draw_vignette()
        if self.debug:
            self._draw_debug(camera)
        if self.paused:
            self._draw_center_message("PAUSED", "Press P to continue")

    def _draw_gradient(self) -> None:
        for y in range(HEIGHT):
            amount = y / HEIGHT
            color = tuple(
                round(top + (bottom - top) * amount)
                for top, bottom in zip(SKY_TOP, SKY_BOTTOM)
            )
            pygame.draw.line(self.screen, color, (0, y), (WIDTH, y))

    def _draw_parallax(self, camera: pygame.Vector2) -> None:
        far_offset = -camera.x * 0.12
        near_offset = -camera.x * 0.28
        moon = (round(770 + far_offset % 1200), 100 - round(camera.y * 0.04))
        pygame.draw.circle(self.screen, (226, 235, 224), moon, 44)

        for layer, offset, color, base_y in (
            (0, far_offset, (68, 101, 125), 365),
            (1, near_offset, (52, 83, 105), 425),
        ):
            points = [(-120, HEIGHT)]
            step = 170 if layer == 0 else 135
            for index in range(-2, 10):
                x = round(index * step + offset % step)
                height = 65 + ((index * 47 + layer * 29) % 90)
                points.extend([(x, base_y), (x + step // 2, base_y - height)])
            points.extend([(WIDTH + 120, HEIGHT), (-120, HEIGHT)])
            pygame.draw.polygon(self.screen, color, points)

    def _draw_factory_background(self, camera: pygame.Vector2) -> None:
        image = self.assets.factory_background
        offset = -round(camera.x * 0.1) % image.get_width()
        y = -80 - round(camera.y * 0.04)
        self.screen.blit(image, (offset - image.get_width(), y))
        self.screen.blit(image, (offset, y))
        self.screen.blit(image, (offset + image.get_width(), y))

        atmosphere = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        atmosphere.fill((17, 29, 45, 64))
        self.screen.blit(atmosphere, (0, 0))

    def _draw_hud(self) -> None:
        panel = pygame.Surface((390, 52), pygame.SRCALPHA)
        panel.fill((18, 24, 34, 185))
        self.screen.blit(panel, (18, 18))
        text = self.font.render(
            f"Lives: {self.lives}    Score: {self.score}    Robots: {len(self.enemies)}",
            True,
            WHITE,
        )
        self.screen.blit(text, (34, 32))

        if self.help_timer > 0:
            help_text = self.font.render(
                "Move: A/D or arrows   Jump: Space   Attack: X   Debug: F3",
                True,
                WHITE,
            )
            background = help_text.get_rect(midbottom=(WIDTH // 2, HEIGHT - 18)).inflate(24, 14)
            pygame.draw.rect(self.screen, (*INK, 210), background, border_radius=10)
            self.screen.blit(help_text, help_text.get_rect(center=background.center))

        if not self.enemies:
            clear = self.large_font.render("FACTORY CLEAR!", True, (255, 221, 107))
            self.screen.blit(clear, clear.get_rect(center=(WIDTH // 2, 82)))

    def _draw_vignette(self) -> None:
        vignette = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for thickness, alpha in ((45, 8), (28, 12), (14, 18)):
            pygame.draw.rect(
                vignette,
                (0, 0, 0, alpha),
                vignette.get_rect(),
                thickness,
                border_radius=thickness,
            )
        self.screen.blit(vignette, (0, 0))

    def _draw_debug(self, camera: pygame.Vector2) -> None:
        player_rect = self.player.rect.move(-round(camera.x), -round(camera.y))
        pygame.draw.rect(self.screen, (75, 255, 125), player_rect, 2)

        for solid in self.level.solids:
            screen_rect = solid.move(-round(camera.x), -round(camera.y))
            if screen_rect.colliderect(self.screen.get_rect()):
                pygame.draw.rect(self.screen, (70, 205, 255), screen_rect, 1)

        for enemy in self.enemies:
            rect = enemy.rect.move(-round(camera.x), -round(camera.y))
            pygame.draw.rect(self.screen, (255, 90, 90), rect, 2)

        spawn = self.level.spawn - camera
        pygame.draw.line(
            self.screen,
            (255, 220, 70),
            (round(spawn.x) - 8, round(spawn.y)),
            (round(spawn.x) + 8, round(spawn.y)),
            2,
        )
        pygame.draw.line(
            self.screen,
            (255, 220, 70),
            (round(spawn.x), round(spawn.y) - 8),
            (round(spawn.x), round(spawn.y) + 8),
            2,
        )

        velocity_end = pygame.Vector2(player_rect.center) + self.player.velocity * 0.12
        pygame.draw.line(
            self.screen,
            (255, 238, 105),
            player_rect.center,
            velocity_end,
            2,
        )

        death_screen_y = round(FALL_DEATH_Y - camera.y)
        line_y = max(0, min(HEIGHT - 1, death_screen_y))
        pygame.draw.line(self.screen, (255, 60, 160), (0, line_y), (WIDTH, line_y), 2)
        label = "FALL KILL PLANE"
        if death_screen_y >= HEIGHT:
            label += " (below view)"
        elif death_screen_y < 0:
            label += " (above view)"
        label_image = self.debug_font.render(label, True, (255, 120, 190))
        self.screen.blit(label_image, (8, max(4, line_y - 22)))

        distance_to_fall = FALL_DEATH_Y - self.player.rect.top
        rows = [
            "DEBUG [F3]",
            f"position: {self.player.position.x:7.1f}, {self.player.position.y:7.1f}",
            f"velocity: {self.player.velocity.x:7.1f}, {self.player.velocity.y:7.1f}",
            f"grounded: {self.player.on_ground}   wall: {self.player.hit_wall}",
            f"fall plane: {FALL_DEATH_Y}   distance: {distance_to_fall:.1f}",
            f"falls detected: {self.fall_count}",
        ]
        if self.last_fall_position is not None:
            rows.append(
                f"last fall: {self.last_fall_position.x:.1f}, "
                f"{self.last_fall_position.y:.1f}"
            )

        panel = pygame.Surface((360, 24 + len(rows) * 20), pygame.SRCALPHA)
        panel.fill((8, 12, 19, 215))
        panel_position = (WIDTH - panel.get_width() - 12, 12)
        self.screen.blit(panel, panel_position)
        for index, row in enumerate(rows):
            color = (255, 220, 70) if index == 0 else WHITE
            image = self.debug_font.render(row, True, color)
            self.screen.blit(
                image,
                (panel_position[0] + 12, panel_position[1] + 10 + index * 20),
            )

    def _draw_center_message(self, title: str, subtitle: str) -> None:
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((10, 14, 22, 165))
        self.screen.blit(shade, (0, 0))
        title_image = self.large_font.render(title, True, WHITE)
        subtitle_image = self.font.render(subtitle, True, WHITE)
        self.screen.blit(title_image, title_image.get_rect(center=(WIDTH / 2, HEIGHT / 2 - 25)))
        self.screen.blit(
            subtitle_image, subtitle_image.get_rect(center=(WIDTH / 2, HEIGHT / 2 + 28))
        )
