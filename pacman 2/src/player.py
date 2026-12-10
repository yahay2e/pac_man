"""Module containing the Player class and character logic."""

import sys
from typing import Tuple, List, Any

try:
    import pygame as py
except ImportError:
    print("Error: pygame module not found.")
    sys.exit(1)


class Player:
    """Represents the Pac-Man player entity and its mechanics."""
    
    def __init__(
        self, start_pos: Tuple[int, int], lives: int,
        level_builder: Any, ghost: List[Any]
    ) -> None:
        """Initialize the player entity with position, lives, and assets."""
        self.levelbuilder = level_builder
        self.x, self.y = start_pos
        self.lives = lives
        self.score = 0
        self.ghost = ghost
        self.skip = False
        self.invincible = False
        self.animation_index = 0.0
        self.animation_speed = 0.1

        spritesheet = py.image.load(
            "Arcade - Pac-Man - Miscellaneous - All Assets_Palettes (1).png"
        ).convert_alpha()
        square_size = 48

        def get_frame(x_pos: int, y_pos: int) -> py.Surface:
            """Extract and scale a single sprite frame from the spritesheet."""
            rect = py.Rect(x_pos, y_pos, 16, 16)
            return py.transform.scale(
                spritesheet.subsurface(rect), (square_size, square_size)
            )

        right_frame_1 = get_frame(303, 692)
        right_frame_2 = get_frame(303, 709)
        right_frame_3 = get_frame(303, 726)
        
        self.animations = {
            "right": [right_frame_1, right_frame_2, right_frame_3],
            "left": [
                py.transform.flip(right_frame_1, True, False),
                py.transform.flip(right_frame_2, True, False),
                right_frame_3
            ],
            "up": [
                py.transform.rotate(right_frame_1, 90),
                py.transform.rotate(right_frame_2, 90),
                right_frame_3
            ],
            "down": [
                py.transform.rotate(right_frame_1, -90),
                py.transform.rotate(right_frame_2, -90),
                right_frame_3
            ],
            "death": [
                get_frame(201, 692), get_frame(218, 692),
                get_frame(235, 692), get_frame(252, 692),
                get_frame(269, 692), get_frame(201, 709),
                get_frame(218, 709), get_frame(235, 709),
                get_frame(252, 709), get_frame(269, 709)
            ]
        }

    def move(
        self, direction: Tuple[int, int], maze_matrix: List[List[int]]
    ) -> bool:
        """Attempt to move the player one step in the given direction."""
        new_x = self.x + direction[0]
        new_y = self.y + direction[1]
        tile = maze_matrix[self.y][self.x]
        rows = len(maze_matrix)
        cols = len(maze_matrix[0])
        
        if not (0 <= new_x < cols and 0 <= new_y < rows):
            return False
            
        if maze_matrix[new_y][new_x] != 15:
            if direction == (-1, 0) and (tile & 8) == 0:
                self.x = new_x
                self.y = new_y
                return True
            if direction == (1, 0) and (tile & 2) == 0:
                self.x = new_x
                self.y = new_y
                return True
            if direction == (0, 1) and (tile & 4) == 0:
                self.x = new_x
                self.y = new_y
                return True
            if direction == (0, -1) and (tile & 1) == 0:
                self.x = new_x
                self.y = new_y
                return True
        return False
            
    def eat_dots(self) -> None:
        """Process dot and super pacgum consumption logic."""
        if (self.x, self.y) in self.levelbuilder.superpacgum_spots:
            self.levelbuilder.superpacgum_spots.remove((self.x, self.y))
            self.score += self.levelbuilder.points_per_super_pacgum
            for ghost in self.ghost:
                ghost.make_edible(10)
        elif (self.x, self.y) in self.levelbuilder.pacgum_spots:
            self.levelbuilder.pacgum_spots.remove((self.x, self.y))
            self.score += self.levelbuilder.points_per_pacgum
