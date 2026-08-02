import random
from typing import Tuple, List


class Ghost:
    """Represents a Ghost entity with autonomous movement and AI logic."""

    def __init__(self, start_pos: Tuple[int, int], color: str) -> None:
        self.spawn_pos = start_pos
        self.x, self.y = start_pos  # (col, row)
        self.color = color
        self.direction = (0, 0)
        self.is_edible = False
        self.edible_timer = 0

    def get_valid_directions(self, maze_matrix: List[List[int]]) -> List[Tuple[int, int]]:
        """Find all valid directions the ghost can move into from current cell."""
        valid_dirs = []
        directions = [(0, -1), (1, 0), (0, 1), (-1, 0)]  # فوق، يمين، تحت، يسار
        current_tile = maze_matrix[self.y][self.x]

        # فحص الجدران بنظام البتات (Bitmask)
        # 1: جدار علوي, 2: جدار أيمن, 4: جدار سفلي, 8: جدار أيسر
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

    def update(self, player_pos: Tuple[int, int], maze_matrix: List[List[int]]) -> None:
        """Update ghost position based on state (Chase vs Edible/Flee)."""
        # إدارة مؤقت حالة الأكل (Edible mode)
        if self.is_edible:
            self.edible_timer -= 1
            if self.edible_timer <= 0:
                self.is_edible = False

        valid_dirs = self.get_valid_directions(maze_matrix)
        if not valid_dirs:
            return

        # تجنب الدوران العكسي المباشر 180 درجة إلا إذا كان مأزقاً مغلقاً (Dead end)
        reverse_dir = (-self.direction[0], -self.direction[1])
        if len(valid_dirs) > 1 and reverse_dir in valid_dirs:
            valid_dirs.remove(reverse_dir)

        if self.is_edible:
            # حالة الهروب: اختيار الحركة التي تزيد المسافة عن باك-مان
            best_dir = max(
                valid_dirs,
                key=lambda d: abs((self.x + d[0]) - player_pos[0]) + abs((self.y + d[1]) - player_pos[1])
            )
            self.direction = best_dir
        else:
            # حالة المطاردة (Chase): اختيار الحركة التي تقرب الشبح من باك-مان
            # مع خيار عشوائي بسيط لجعل الشبح غير متوقع
            if random.random() < 0.2:  # 20% حركة عشوائية
                self.direction = random.choice(valid_dirs)
            else:
                best_dir = min(
                    valid_dirs,
                    key=lambda d: abs((self.x + d[0]) - player_pos[0]) + abs((self.y + d[1]) - player_pos[1])
                )
                self.direction = best_dir

        # تنفيذ الحركة
        self.x += self.direction[0]
        self.y += self.direction[1]

    def make_edible(self, duration_frames: int = 300) -> None:
        """Make ghost edible for a certain duration (e.g., 5 seconds at 60fps)."""
        self.is_edible = True
        self.edible_timer = duration_frames

    def reset_to_spawn(self) -> None:
        """Respawn the ghost back to its starting corner."""
        self.x, self.y = self.spawn_pos
        self.is_edible = False
        self.direction = (0, 0)