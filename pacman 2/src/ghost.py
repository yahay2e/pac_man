"""Module containing the Ghost entity class and its AI behaviors."""

import random
import sys
from typing import Tuple, List

try:
    import pygame as py
except ImportError:
    print("Error: pygame module not found.")
    sys.exit(1)


class Ghost:
    """Represents a Ghost entity with autonomous movement and AI logic."""

    def __init__(self, start_pos: Tuple[int, int], color: str) -> None:
        """Initialize the ghost with a starting position and color."""
        self.spawn_pos = start_pos
        self.x, self.y = start_pos
        self.color = color
        self.original_color = color
        self.direction: Tuple[int, int] = (0, 0)
        self.is_edible = False
        self.state = "CHASE"
        self.respawn_timer = 0
        self.edible_timer = 0
        self.move_counter = 0
        self.move_delay = 25
        self.ghosts_frozen = False
        self.animation_index = 0.0
        self.animation_speed = 0.1

        spritesheet = py.image.load(
            "Arcade - Pac-Man - Miscellaneous - All Assets_Palettes (1).png"
        ).convert_alpha()
        square_size = 48

        def get_frame(x: int, y: int) -> py.Surface:
            """Extract and scale a single sprite frame from the spritesheet."""
            rect = py.Rect(x, y, 16, 16)
            return py.transform.scale(
                spritesheet.subsurface(rect), (square_size, square_size)
            )

        self.animations = {
            "red": {
                "right": [get_frame(1, 83), get_frame(18, 83)],
                "left": [get_frame(69, 83), get_frame(86, 83)],
                "up": [get_frame(103, 83), get_frame(120, 83)],
                "down": [get_frame(35, 83), get_frame(52, 83)],
                "death": [get_frame(1, 168), get_frame(18, 168)],
            },
            "cyan": {
                "right": [get_frame(401, 83), get_frame(418, 83)],
                "left": [get_frame(469, 83), get_frame(486, 83)],
                "up": [get_frame(503, 83), get_frame(520, 83)],
                "down": [get_frame(435, 83), get_frame(452, 83)],
                "death": [get_frame(401, 168), get_frame(418, 168)],
            },
            "orange": {
                "right": [get_frame(601, 83), get_frame(618, 83)],
                "left": [get_frame(669, 83), get_frame(686, 83)],
                "up": [get_frame(703, 83), get_frame(720, 83)],
                "down": [get_frame(635, 83), get_frame(652, 83)],
                "death": [get_frame(601, 168), get_frame(618, 168)],
            },
            "pink": {
                "right": [get_frame(201, 83), get_frame(218, 83)],
                "left": [get_frame(269, 83), get_frame(286, 83)],
                "up": [get_frame(303, 83), get_frame(320, 83)],
                "down": [get_frame(235, 83), get_frame(252, 83)],
                "death": [get_frame(201, 168), get_frame(218, 168)],
            }
        }

    def get_valid_directions(
        self, maze_matrix: List[List[int]]
    ) -> List[Tuple[int, int]]:
        """Find all valid directions the ghost can move into from current cell."""
        valid_dirs = []
        directions = [(0, -1), (1, 0), (0, 1), (-1, 0)]
        current_tile = maze_matrix[self.y][self.x]

        for dx, dy in directions:
            if dy == -1 and not (current_tile & 1):
                valid_dirs.append((dx, dy))
            elif dx == 1 and not (current_tile & 2):
                valid_dirs.append((dx, dy))
            elif dy == 1 and not (current_tile & 4):
                valid_dirs.append((dx, dy))
            elif dx == -1 and not (current_tile & 8):
                valid_dirs.append((dx, dy))

        return valid_dirs

    def move_smart(
        self, maze_matrix: List[List[int]], target_pos: Tuple[int, int],
        flee: bool, move_delay: int
    ) -> bool:
        """Smart algorithm choosing the best direction based on Manhattan distance."""
        self.move_counter += 1
        self.move_delay = move_delay
        if self.move_counter < self.move_delay:
            return False

        self.move_counter = 0
        valid_dirs = self.get_valid_directions(maze_matrix)
        opp = (-self.direction[0], -self.direction[1])

        if len(valid_dirs) > 1 and opp in valid_dirs:
            valid_dirs.remove(opp)

        best_dist = -1 if flee else float('inf')
        best_dirs = []

        px, py_pos = target_pos

        for dx, dy in valid_dirs:
            nx, ny = self.x + dx, self.y + dy
            dist = abs(nx - px) + abs(ny - py_pos)

            if flee:
                if dist > best_dist:
                    best_dist = dist
                    best_dirs = [(dx, dy)]
                elif dist == best_dist:
                    best_dirs.append((dx, dy))
            else:
                if dist < best_dist:
                    best_dist = dist
                    best_dirs = [(dx, dy)]
                elif dist == best_dist:
                    best_dirs.append((dx, dy))

        if best_dirs:
            x, y = random.choice(best_dirs)
        else:
            x, y = random.choice(valid_dirs)

        self.direction = (x, y)
        self.x += x
        self.y += y
        return True

    def update(
        self, maze_matrix: List[List[int]], player_pos: Tuple[int, int]
    ) -> None:
        """Update the ghost's state and execute movement decision."""
        if self.state == "RESPAWN":
            self.color = self.original_color
            self.respawn_timer -= 1
            if self.respawn_timer <= 0:
                self.state = "CHASE"
        elif self.state == "CHASE":
            if not self.ghosts_frozen:
                self.move_smart(maze_matrix, player_pos, flee=False, move_delay=25)
        elif self.state == "EDIBLE":
            self.edible_timer -= 1
            if self.edible_timer <= 0:
                self.color = self.original_color
                self.state = "CHASE"
                if not self.ghosts_frozen:
                    self.move_smart(
                        maze_matrix, player_pos, flee=False, move_delay=25
                    )
            else:
                self.color = "blue"
                if not self.ghosts_frozen:
                    self.move_smart(
                        maze_matrix, player_pos, flee=True, move_delay=35
                    )

    def make_edible(self, duration_seconds: int = 10) -> None:
        """Switch the ghost into an edible state for a specified duration."""
        if self.state != "RESPAWN":
            self.state = "EDIBLE"
            self.edible_timer = 60 * duration_seconds
            self.move_counter = 0
            self.color = "blue"

    # def move_randomly(self, maze_matrix: List[List[int]], move_delay: int) -> bool:
    #     self.move_counter += 1
    #     self.move_delay = move_delay
    #     if self.move_counter < self.move_delay:
    #         return False
            
    #     self.move_counter = 0
    #     valid_dirs = self.get_valid_directions(maze_matrix)
    #     opp = (-self.direction[0], -self.direction[1])
    #     if len(valid_dirs) > 1 and opp in valid_dirs:
    #         valid_dirs.remove(opp)
    #     x, y = random.choice(valid_dirs)
    #     self.direction = (x, y)
    #     self.x = self.x + x
    #     self.y = self.y + y
    #     rows = len(maze_matrix)
    #     cols = len(maze_matrix[0])
    #     if not (0 <= x < cols and 0 <= y < rows):
    #         return False
    #     return True

    # def update(self, maze_matrix) -> None:
    #     if self.state == "RESPAWN":
    #         self.color = self.original_color
    #         self.respawn_timer -= 1
    #         if self.respawn_timer <= 0:
    #             self.state = "CHASE"
    #     elif self.state == "CHASE":
    #         if self.ghosts_frozen == False:
    #             self.move_randomly(maze_matrix, 25)
    #     elif self.state == "EDIBLE":
    #         self.edible_timer -= 1
    #         if self.edible_timer <= 0:
    #             self.color = self.original_color
    #             self.state = "CHASE"
    #             if self.ghosts_frozen == False:
    #                 self.move_randomly(maze_matrix, 25)
    #         else:
    #             self.color = "blue"
    #             if self.ghosts_frozen == False:
    #                 self.move_randomly(maze_matrix, 30)
