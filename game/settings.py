"""Shared constants for the Pygame platformer."""

# Physical window resolution.
WIDTH = 1920
HEIGHT = 1080

# Visual scale of the game inside the window. For example, 1920x1080 at 2.0
# renders a 960x540 game view and upscales it, preserving gameplay proportions.
# Increase this to make the game appear larger; decrease it to see more world.
GAME_SCALE = 2.0
VIEW_WIDTH = max(1, round(WIDTH / GAME_SCALE))
VIEW_HEIGHT = max(1, round(HEIGHT / GAME_SCALE))
FPS = 60
TITLE = "Untitled Game 1"

DEBUG_MODE = True

# Grid size used by the standalone level_editor.py tool.
EDITOR_GRID_SIZE = 20

SKY_TOP = (35, 55, 94)
SKY_BOTTOM = (112, 169, 194)
INK = (24, 29, 38)
WHITE = (244, 247, 250)
PINK = (247, 112, 166)
PINK_LIGHT = (255, 186, 211)
ROBOT = (116, 132, 154)
ROBOT_EYE = (255, 86, 89)
GRASS = (93, 174, 116)
DIRT = (83, 70, 66)
PLATFORM_EDGE = (154, 126, 105)

GRAVITY = 1600.0
PLAYER_SPEED = 285.0
PLAYER_ACCELERATION = 2200.0
PLAYER_FRICTION = 2500.0
JUMP_SPEED = 650.0
WALL_JUMP_X = 430.0
WALL_SLIDE_SPEED = 150.0

WORLD_WIDTH = 2600
WORLD_HEIGHT = 900
FALL_DEATH_Y = WORLD_HEIGHT + 60

PLAYER_SHOT_COOLDOWN = 0.25

ENEMY_SHOT_COOLDOWN = 2.0
ENEMY_SHOT_JITTER = 0.2
