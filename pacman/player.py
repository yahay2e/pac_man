from typing import Tuple, List

class Player:
    """Represents the Pac-Man player entity."""
    
    def __init__(self, start_pos: Tuple[int, int], lives: int) -> None:
        self.x, self.y = start_pos  # (col, row)
        self.lives = lives
        self.score = 0

    def move(self, direction: Tuple[int, int], maze_matrix: List[List[int]]) -> bool:
        """Attempt to move player one step in the given direction."""
        dx, dy = direction
        height = len(maze_matrix)
        width = len(maze_matrix[0])
        
        target_x = self.x + dx
        target_y = self.y + dy

        # التحقق من حدود المتاهة
        if not (0 <= target_x < width and 0 <= target_y < height):
            return False

        current_tile = maze_matrix[self.y][self.x]
        
        # فحص الجدران بنظام البتات (Bitmask)
        if dy == -1 and (current_tile & 1): return False  # جدار في الأعلى
        if dx == 1 and (current_tile & 2): return False   # جدار في اليمين
        if dy == 1 and (current_tile & 4): return False   # جدار في الأسفل
        if dx == -1 and (current_tile & 8): return False  # جدار في اليسار

        # الانتقال وتأكيد الحركة
        self.x = target_x
        self.y = target_y
        return True

    def update(self, maze_matrix: List[List[int]]) -> None:
        pass