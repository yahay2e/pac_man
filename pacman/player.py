from typing import Tuple, List

class Player:
    """Represents the Pac-Man player entity."""
    
    def __init__(self, start_pos: Tuple[int, int], lives: int) -> None:
        self.x, self.y = start_pos  # (col, row)
        self.lives = lives
        self.score = 0

    def move(self, direction: Tuple[int, int], maze_matrix: List[List[int]]) -> bool:
        """Attempt to move player one step in the given direction."""
        new_x = self.x + direction[0]
        new_y = self.y + direction[1]
        tile = maze_matrix[self.y][self.x]
        if maze_matrix[new_y][new_x] != 15:
            if direction == (-1, 0) and tile & 1 == 0:
                self.x = new_x
                self.y = new_y
                return True
            elif direction == (1, 0) and tile & 4 == 0:
                self.x = new_x
                self.y = new_y
                return True
            elif direction == (0, 1) and tile & 2 == 0:
                self.x = new_x
                self.y = new_y

                return True
            elif direction == (0, -1) and tile & 8 == 0:
                self.x = new_x
                self.y = new_y
                return True
        return False
            

    def update(self, maze_matrix: List[List[int]]) -> None:
        pass
