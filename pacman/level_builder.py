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
        self.width: int = data.level[cur_level].width
        self.height: int = data.level[cur_level].height
        self.ghost_positions: list = []
        self.level_max_time = data.level_max_time
        self.superpacgum_spots: list = []
        self.pacgum_spots: list = []
        self.center = (self.width // 2  , self.height // 2)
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
        x, y = self.width // 2, self.height // 2
        
        # 2. إذا كان المركز جداراً مغلقاً (42)، انزل أو اصعد خلية واحدة فارغة تلقائياً
        if self.maze._maze[y][x] == 15:
            for dy in [-1, 1, -2, 2]:
                if self.maze._maze[y + dy][x] != 15:
                    y += dy
                    break
                    
        self.center = (x, y)
        self.set_superpacgum()
        self.set_pacgum()

    def set_pacgum(self) -> None:
        """Generate Pacgum coordinates strictly avoiding walls, ghosts,
        and super-pacgum corners."""
        forbidden_spots = set(self.superpacgum_spots)
        forbidden_spots.add(self.center)
        for y, row in enumerate(self.maze._maze):
            for x, tile in enumerate(row):
                if (x, y) not in forbidden_spots and tile != 15:
                    if random.randint(1, 100) <= 80:
                        self.pacgum_spots.append((x, y))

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
        top_right: Tuple = (0, self.height - 1)
        bottom_left: Tuple = (self.width - 1, 0)
        bottom_right: Tuple = (self.width - 1, self.height - 1)
        self.superpacgum_spots.extend([top_left, top_right, bottom_left,
                                         bottom_right])


class Render():
    def __init__(self, parser: JsonParser, levelbuilder: LevelBuilder) -> None:
        self.parser = parser
        self.levelbuilder = levelbuilder
        py.init()
        self.screen = py.display.set_mode((1024, 768))
        py.display.set_caption("Pac-Man")
        self.clock = py.time.Clock()
        self.zoom = 1.0
        self.pen = (0, 0)
        self.dragging = False
        self.playing = False
        self.levelbuilder.set_pacgum()
        self.levelbuilder.set_superpacgum()
        self.ghost = []
        colors = ["red", "pink", "cyan", "orange"]
        for idx, pos in enumerate(self.levelbuilder.ghost_positions):
            self.ghost.append(Ghost(pos, colors[idx]))
        self.ghost_move_counter = 0
        self.start_x = self.levelbuilder.width // 2
        self.start_y = self.levelbuilder.height // 2
        self.player = Player((self.start_x, self.start_y),
                             self.levelbuilder.lives)
        self.dynamic_scale = min(
                        1024 // self.levelbuilder.width,
                        768 // self.levelbuilder.height)
        
        # self.assets = {
        #     "pac_man": py.image.load()
        # }

    def world_to_screen(self, x: int, y: int) -> Tuple[int, int]:
        """Convert world coordinates to screen pixel coordinates."""
        screen_x = int(self.pen[0] + x * self.zoom * self.dynamic_scale)
        screen_y = int(self.pen[1] + y * self.zoom * self.dynamic_scale)
        return (screen_x, screen_y)

    def draw_maze(self) -> None:
        square_size = int(self.dynamic_scale * self.zoom)
        for y, row in enumerate(self.levelbuilder.maze._maze):
            for x, tile in enumerate(row):
                screen_x, screen_y = self.world_to_screen(x, y)
                
                # رسم مربعات رقم 42 المغلقة في المنتصف
                if tile == 15:
                    py.draw.rect(self.screen, "blue", (screen_x, screen_y,
                                                       square_size,
                                                       square_size))
                else:
                    thickness = 2
                    if tile & 1:  # جدار علوي
                        py.draw.line(self.screen, "blue", (screen_x, screen_y),
                                     (screen_x + square_size, screen_y),
                                     thickness)
                    if tile & 2:  # جدار أيمن
                        py.draw.line(self.screen, "blue", (screen_x +
                                                           square_size,
                                                           screen_y),
                                     (screen_x + square_size, screen_y + square_size),
                                     thickness)
                    if tile & 4:  # جدار سفلي
                        py.draw.line(self.screen, "blue", (screen_x,
                                                           screen_y + square_size),
                                     (screen_x + square_size, screen_y + square_size), thickness)
                    if tile & 8:  # جدار أيسر
                        py.draw.line(self.screen, "blue", (screen_x,
                                                           screen_y), (screen_x,
                                                                       screen_y + square_size), thickness)

    def draw_supergum(self) -> None:
        square_size = int(self.dynamic_scale * self.zoom)
        for x, y in self.levelbuilder.superpacgum_spots:
            screen_x, screen_y = self.world_to_screen(x, y)
            center_x = screen_x + (square_size // 2)
            center_y = screen_y + (square_size // 2)
            
            # دائرة كبيرة بنصف قطر يعادل ربع حجم المربع
            radius = max(6, square_size // 4)
            py.draw.circle(self.screen, "yellow", (center_x, center_y), radius)
        
        for x, y in self.levelbuilder.pacgum_spots:
            screen_x, screen_y = self.world_to_screen(x, y)
            center_x = screen_x + (square_size // 2)
            center_y = screen_y + (square_size // 2)
            
            py.draw.circle(self.screen, "white", (center_x, center_y), 3)

    def draw_player(self) -> None:
        square_size = int(self.dynamic_scale * self.zoom)
        x, y = self.levelbuilder.center
        screen_x, screen_y = self.world_to_screen(x, y)
        center_x = screen_x + (square_size // 2)
        center_y = screen_y + (square_size // 2)
        radius = max(6, square_size // 4)
        py.draw.circle(self.screen, "red", (center_x, center_y), radius)

    def run(self) -> None:
            running = True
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
                        move_dir: tuple | None = None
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
                if move_dir:
                    self.player.move(move_dir, self.levelbuilder.maze._maze)
                self.screen.fill("black")
                if not running:
                    break
                self.draw_maze()
                self.draw_supergum()
                self.draw_player()
                py.display.update()
                self.clock.tick(60)

            py.quit()
