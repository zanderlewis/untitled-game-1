"""Editing controls shared by the standalone level editor."""

from __future__ import annotations

import pygame

from level import Level
from settings import EDITOR_GRID_SIZE, HEIGHT, WHITE, WIDTH, WORLD_HEIGHT, WORLD_WIDTH


class LevelEditor:
    MODES = ("solid", "enemy", "player", "erase")

    def __init__(self, level: Level, enabled: bool = False) -> None:
        self.level = level
        self.enabled = enabled
        self.mode = "solid"
        self.drag_start: pygame.Vector2 | None = None
        self.drag_current: pygame.Vector2 | None = None
        self.pan_last: pygame.Vector2 | None = None
        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 19)
        self.status = "Editor ready"
        self.status_timer = 2.0
        self.history = [self.capture_state()]
        self.history_index = 0

    def toggle(self) -> bool:
        self.enabled = not self.enabled
        self.drag_start = None
        self.drag_current = None
        self.set_status("Editor enabled" if self.enabled else "Editor disabled")
        return self.enabled

    def set_status(self, message: str) -> None:
        self.status = message
        self.status_timer = 2.5

    def update(self, dt: float, camera: pygame.Vector2) -> None:
        self.status_timer = max(0, self.status_timer - dt)
        keys = pygame.key.get_pressed()
        direction = pygame.Vector2(
            int(keys[pygame.K_d] or keys[pygame.K_RIGHT])
            - int(keys[pygame.K_a] or keys[pygame.K_LEFT]),
            int(keys[pygame.K_s] or keys[pygame.K_DOWN])
            - int(keys[pygame.K_w] or keys[pygame.K_UP]),
        )
        if direction.length_squared():
            direction = direction.normalize()
            camera += direction * 600 * dt
            camera.x = max(0, min(camera.x, WORLD_WIDTH - WIDTH))
            camera.y = max(0, min(camera.y, WORLD_HEIGHT - HEIGHT))

    def handle_event(
        self, event: pygame.event.Event, camera: pygame.Vector2
    ) -> str | None:
        if not self.enabled:
            return None

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_z and event.mod & pygame.KMOD_CTRL:
                if event.mod & pygame.KMOD_SHIFT:
                    self.redo()
                else:
                    self.undo()
                return "changed"
            elif event.key == pygame.K_y and event.mod & pygame.KMOD_CTRL:
                self.redo()
                return "changed"
            elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                self.mode = self.MODES[event.key - pygame.K_1]
                self.set_status(f"Tool: {self.mode}")
            elif event.key == pygame.K_s and event.mod & pygame.KMOD_CTRL:
                self.level.save()
                self.set_status(f"Saved {self.level.path.name}")
                return "saved"
            elif event.key == pygame.K_l and event.mod & pygame.KMOD_CTRL:
                self.level.load()
                self.history = [self.capture_state()]
                self.history_index = 0
                self.set_status(f"Reloaded {self.level.path.name}")
                return "reload"
            elif event.key in (pygame.K_DELETE, pygame.K_BACKSPACE):
                if self.erase_at(self.mouse_world(camera)):
                    self.commit()
                return "changed"

        if event.type == pygame.MOUSEWHEEL:
            camera.y -= event.y * 80
            camera.x += event.x * 80
            camera.x = max(0, min(camera.x, WORLD_WIDTH - WIDTH))
            camera.y = max(0, min(camera.y, WORLD_HEIGHT - HEIGHT))
            return None

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 2:
                self.pan_last = pygame.Vector2(event.pos)
                return None
            if event.pos[1] >= HEIGHT - 72:
                if event.button == 1:
                    for index, rectangle in enumerate(self.tool_rectangles()):
                        if rectangle.collidepoint(event.pos):
                            self.mode = self.MODES[index]
                            self.set_status(f"Tool: {self.mode}")
                return None
            world = self.world_position(event.pos, camera)
            if event.button == 1:
                if self.mode == "solid":
                    self.drag_start = self.snap(world)
                    self.drag_current = self.drag_start.copy()
                elif self.mode == "enemy":
                    self.level.enemy_spawns.append(self.snap(world))
                    self.commit()
                    self.set_status("Enemy spawn added")
                    return "changed"
                elif self.mode == "player":
                    self.level.spawn = self.snap(world)
                    self.commit()
                    self.set_status("Player spawn moved")
                    return "changed"
                else:
                    if self.erase_at(world):
                        self.commit()
                    return "changed"
            elif event.button == 3:
                if self.erase_at(world):
                    self.commit()
                return "changed"

        if event.type == pygame.MOUSEMOTION:
            if self.pan_last is not None:
                current = pygame.Vector2(event.pos)
                camera -= current - self.pan_last
                camera.x = max(0, min(camera.x, WORLD_WIDTH - WIDTH))
                camera.y = max(0, min(camera.y, WORLD_HEIGHT - HEIGHT))
                self.pan_last = current
                return None
            if self.drag_start is not None:
                self.drag_current = self.snap(self.world_position(event.pos, camera))

        if event.type == pygame.MOUSEBUTTONUP:
            if event.button == 2:
                self.pan_last = None
            elif event.button == 1:
                if self.drag_start is not None and self.drag_current is not None:
                    rectangle = self.drag_rectangle()
                    if rectangle.width and rectangle.height:
                        self.level.solids.append(rectangle)
                        self.commit()
                        self.set_status(
                            f"Platform added: {rectangle.width}x{rectangle.height}"
                        )
                    self.drag_start = None
                    self.drag_current = None
                    return "changed"
        return None

    def erase_at(self, world: pygame.Vector2) -> bool:
        point = (round(world.x), round(world.y))
        for index in range(len(self.level.solids) - 1, -1, -1):
            if self.level.solids[index].collidepoint(point):
                del self.level.solids[index]
                self.set_status("Platform removed")
                return True
        for index in range(len(self.level.enemy_spawns) - 1, -1, -1):
            if self.level.enemy_spawns[index].distance_to(world) < 30:
                del self.level.enemy_spawns[index]
                self.set_status("Enemy spawn removed")
                return True
        self.set_status("Nothing to erase")
        return False

    def capture_state(
        self,
    ) -> tuple[
        tuple[float, float],
        tuple[tuple[float, float], ...],
        tuple[tuple[int, int, int, int], ...],
    ]:
        return (
            (self.level.spawn.x, self.level.spawn.y),
            tuple((position.x, position.y) for position in self.level.enemy_spawns),
            tuple(
                (solid.x, solid.y, solid.width, solid.height)
                for solid in self.level.solids
            ),
        )

    def restore_state(
        self,
        state: tuple[
            tuple[float, float],
            tuple[tuple[float, float], ...],
            tuple[tuple[int, int, int, int], ...],
        ],
    ) -> None:
        spawn, enemies, solids = state
        self.level.spawn = pygame.Vector2(spawn)
        self.level.enemy_spawns = [pygame.Vector2(position) for position in enemies]
        self.level.solids = [pygame.Rect(values) for values in solids]

    def commit(self) -> None:
        state = self.capture_state()
        if state == self.history[self.history_index]:
            return
        del self.history[self.history_index + 1 :]
        self.history.append(state)
        if len(self.history) > 100:
            self.history.pop(0)
        self.history_index = len(self.history) - 1

    def undo(self) -> None:
        if self.history_index == 0:
            self.set_status("Nothing to undo")
            return
        self.history_index -= 1
        self.restore_state(self.history[self.history_index])
        self.set_status("Undo")

    def redo(self) -> None:
        if self.history_index >= len(self.history) - 1:
            self.set_status("Nothing to redo")
            return
        self.history_index += 1
        self.restore_state(self.history[self.history_index])
        self.set_status("Redo")

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        if not self.enabled:
            return
        self._draw_grid(surface, camera)

        for position in self.level.enemy_spawns:
            center = position - camera + pygame.Vector2(21, 23)
            pygame.draw.circle(surface, (255, 85, 85), center, 16, 3)
            pygame.draw.line(
                surface, (255, 85, 85), center - (7, 0), center + (7, 0), 2
            )

        spawn = self.level.spawn - camera + pygame.Vector2(19, 26)
        pygame.draw.circle(surface, (90, 255, 135), spawn, 18, 3)
        pygame.draw.line(surface, (90, 255, 135), spawn - (8, 0), spawn + (8, 0), 2)
        pygame.draw.line(surface, (90, 255, 135), spawn - (0, 8), spawn + (0, 8), 2)

        if self.drag_start is not None:
            preview = self.drag_rectangle().move(-round(camera.x), -round(camera.y))
            fill = pygame.Surface(preview.size, pygame.SRCALPHA)
            fill.fill((75, 205, 255, 90))
            surface.blit(fill, preview)
            pygame.draw.rect(surface, (75, 205, 255), preview, 2)

        self._draw_toolbar(surface)

    def _draw_grid(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        color = (130, 180, 205, 45)
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        start_x = -round(camera.x) % EDITOR_GRID_SIZE
        start_y = -round(camera.y) % EDITOR_GRID_SIZE
        for x in range(start_x, WIDTH, EDITOR_GRID_SIZE):
            pygame.draw.line(overlay, color, (x, 0), (x, HEIGHT))
        for y in range(start_y, HEIGHT, EDITOR_GRID_SIZE):
            pygame.draw.line(overlay, color, (0, y), (WIDTH, y))
        surface.blit(overlay, (0, 0))

    def _draw_toolbar(self, surface: pygame.Surface) -> None:
        panel = pygame.Surface((WIDTH, 72), pygame.SRCALPHA)
        panel.fill((8, 12, 19, 230))
        surface.blit(panel, (0, HEIGHT - panel.get_height()))

        title = self.font.render("LEVEL EDITOR", True, (255, 220, 70))
        surface.blit(title, (14, HEIGHT - 62))
        instructions = (
            "Left: place   Right: erase   Middle/WASD: pan   "
            "Ctrl+Z/Y: undo/redo   Ctrl+S: save   Ctrl+L: reload"
        )
        labels = ("1 Platform", "2 Enemy", "3 Player", "4 Erase")
        for index, (rectangle, label) in enumerate(zip(self.tool_rectangles(), labels)):
            active = self.mode == self.MODES[index]
            pygame.draw.rect(
                surface,
                (58, 132, 105) if active else (35, 48, 62),
                rectangle,
                border_radius=6,
            )
            pygame.draw.rect(surface, (90, 255, 135) if active else (90, 110, 125), rectangle, 2, border_radius=6)
            image = self.small_font.render(label, True, WHITE)
            surface.blit(image, image.get_rect(center=rectangle.center))
        surface.blit(
            self.small_font.render(instructions, True, WHITE), (14, HEIGHT - 31)
        )

        if self.status_timer > 0:
            status = self.small_font.render(self.status, True, (255, 220, 70))
            surface.blit(status, (WIDTH - status.get_width() - 15, HEIGHT - 31))

    @staticmethod
    def tool_rectangles() -> list[pygame.Rect]:
        return [
            pygame.Rect(170 + index * 112, HEIGHT - 64, 104, 28)
            for index in range(4)
        ]

    def drag_rectangle(self) -> pygame.Rect:
        assert self.drag_start is not None and self.drag_current is not None
        left = min(self.drag_start.x, self.drag_current.x)
        top = min(self.drag_start.y, self.drag_current.y)
        width = abs(self.drag_current.x - self.drag_start.x) + EDITOR_GRID_SIZE
        height = abs(self.drag_current.y - self.drag_start.y) + EDITOR_GRID_SIZE
        return pygame.Rect(round(left), round(top), round(width), round(height))

    @staticmethod
    def world_position(
        screen_position: tuple[int, int], camera: pygame.Vector2
    ) -> pygame.Vector2:
        return pygame.Vector2(screen_position) + camera

    def mouse_world(self, camera: pygame.Vector2) -> pygame.Vector2:
        return self.world_position(pygame.mouse.get_pos(), camera)

    @staticmethod
    def snap(position: pygame.Vector2) -> pygame.Vector2:
        return pygame.Vector2(
            round(position.x / EDITOR_GRID_SIZE) * EDITOR_GRID_SIZE,
            round(position.y / EDITOR_GRID_SIZE) * EDITOR_GRID_SIZE,
        )
