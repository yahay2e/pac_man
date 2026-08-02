from mazegenerator import MazeGenerator
from parsing import JsonParser
import random
from typing import Tuple
from player import Player
from ghost import Ghost
try:
    import pygame as py
except Exception:
    print("not found py")
    exit()


class LevelBuilder():
    def __init__(self, data: JsonParser, cur_level: int) -> None:
        self.data = data
        self.cur_level = cur_level
        self.highscore_filename = data.highscore_filename
        self.level = data.level
        self.lives = data.lives
        self.pacgum = data.pacgum
        self.points_per_ghost = data.points_per_ghost
        self.points_per_super_pacgum = data.points_per_super_pacgum
        self.points_per_pacgum = data.points_per_pacgum
        self.seed = data.seed
        self.width: int = self.level[self.cur_level].width
        self.height: int = self.level[self.cur_level].height
        self.ghost_positions: list = []
        self.level_max_time = data.level_max_time
        self.chosen_pacgum_spots: list
        try:
            if cur_level == 0:
                seed = 42
            else:
                seed = random.randint(0, 99999)
            self.maze = MazeGenerator(size=(self.width, self.height),
                                      perfect=False,
                                      seed=seed)
        except Exception as e:
            print(e)
            self.maze = MazeGenerator(perfect=False)
        self.set_pacgum()
        self.set_superpacgum()

    def set_pacgum(self) -> None:
        """Generate Pacgum coordinates strictly avoiding walls, ghosts,
        and super-pacgum corners."""

    def set_ghosts(self) -> list:
        """Set the 4 ghosts positions in the four corners of the maze
        accurately."""
        top_left: Tuple[int, int] = (0, 0)
        top_right: Tuple[int, int] = (self.width - 1, 0)
        bottom_left: Tuple[int, int] = (0, self.height - 1)
        bottom_right: Tuple[int, int] = (self.width - 1, self.height - 1)

        self.ghost_positions = [top_left, top_right, bottom_left, bottom_right]
        return self.ghost_positions

    def set_superpacgum(self) -> None:
        top_left: Tuple = (0, 0)
        top_right: Tuple = (0, self.width - 1)
        bottom_left: Tuple = (self.height - 1, 0)
        bottom_right: Tuple = (self.height - 1, self.width - 1)
        self.ghost_positions.extend([top_left, top_right, bottom_left,
                                     bottom_right])


class Render():
    def __init__(self, parser: JsonParser, levelbuilder: LevelBuilder) -> None:
        self.parser = parser
        self.levelbuilder = levelbuilder
        py.init()
        self.pen = py.display.set_mod((1024, 768))
        py.display.set_caption("Pac-Man")
        self.clock = py.time.clock()
        self.zoom = 1.0
        self.pen = (0, 0)
        self.dragging = False
        self.playing = False
        self.levelbuilder.set_pacgum()
        self.levelbuilder.set_superpacgum()
        self.ghost = self.levelbuilder.ghost_positions
        self.player = Player((self.levelbuilder.width // 2,
                              self.levelbuilder.height // 2),
                             self.parser.lives)
        self.assets = {
            "pac_man": py.image.load
        }

    def world_to_screen(self, x: int, y: int) -> Tuple[int, int]:
        """Convert world coordinates to screen pixel coordinates."""
        dynamic_scale = min(
            1024 // self.levelbuilder.width, 768 // self.levelbuilder.height)
        screen_x = int(self.pen[0] + x * self.zoom * dynamic_scale)
        screen_y = int(self.pen[1] + y * self.zoom * dynamic_scale)
        return (screen_x, screen_y)

    def run(self) -> None:
            running = True
            dynamic_scale = min(
                1024 // self.levelbuilder.width,
                768 // self.levelbuilder.height)
            while running:
                # 1. معالجة الأحداث وحركة اللاعب
                for event in py.event.get():
                    if event.type == py.QUIT:
                        running = False
                    elif event.type == py.KEYDOWN:
                        if event.key == py.K_ESCAPE:
                            running = False
                        elif event.key == py.K_EQUALS:
                            if self.zoom <= 1.8:
                                self.zoom += 0.1
                        elif event.key == py.K_MINUS:
                            if self.zoom >= 0.8:
                                self.zoom -= 0.1
                        elif event.key == py.K_SPACE:
                            self.playing = not self.playing

                        # التقاط أسهم الحركة وتنفيذ الحركة والأكل فوراً
                        move_dir = None
                        if event.key in (py.K_UP, py.K_w):
                            move_dir = (0, -1)
                        elif event.key in (py.K_DOWN, py.K_s):
                            move_dir = (0, 1)
                        elif event.key in (py.K_LEFT, py.K_a):
                            move_dir = (-1, 0)
                        elif event.key in (py.K_RIGHT, py.K_d):
                            move_dir = (1, 0)

                    elif event.type == py.MOUSEBUTTONDOWN:
                        self.dragging = True
                        self.drag_start = event.pos
                    elif event.type == py.MOUSEMOTION and self.dragging:
                        dx = event.pos[0] - self.drag_start[0]
                        dy = event.pos[1] - self.drag_start[1]
                        self.pen = (self.pen[0] + dx, self.pen[1] + dy)
                        self.drag_start = event.pos
                    elif event.type == py.MOUSEBUTTONUP:
                        self.dragging = False

                if not running:
                    break

                py.display.update()
                self.clock.tick(60)

            py.quit()
