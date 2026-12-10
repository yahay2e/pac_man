"""Module for the standalone Nightmare (Horror) Mode."""

import json
import math
import random
import sys
from typing import Tuple, Any, List, Dict

from mazegenerator import MazeGenerator
from parsing import JsonParser
from player import Player
from ghost import Ghost

try:
    import pygame as py
except ImportError:
    print("Error: pygame module not found.")
    sys.exit(1)

HORROR_GHOST_ASSETS: List[str] = [
    "assets/horror/ghost1.png",
    "assets/horror/ghost2.png",
    "assets/horror/ghost3.png",
    "assets/horror/ghost4.png",
]

SND_DRONE: str = "assets/horror/sounds/ambient_drone.mp3"
SND_WIND: str = "assets/horror/sounds/ambient_wind.mp3"


class _DummySound:
    """A silent dummy sound class used when audio fails to load."""
    
    def play(self, *args: Any, **kwargs: Any) -> None:
        """Mock play method."""
        pass

    def set_volume(self, *args: Any, **kwargs: Any) -> None:
        """Mock set_volume method."""
        pass


class HorrorPlayer(Player):
    """Player entity designed specifically for Nightmare Mode."""
    
    def __init__(
        self, start_pos: Tuple[int, int], lives: int,
        level_builder: Any, ghost: List[Any]
    ) -> None:
        """Initialize the horror player with specific dark assets."""
        super().__init__(start_pos, lives, level_builder, ghost)
        try:
            horror_img = py.image.load("assets/horror/evilpac.png").convert_alpha()
            square_size = 48
            horror_img = py.transform.scale(horror_img, (square_size, square_size))
            empty = py.Surface((square_size, square_size), flags=py.SRCALPHA)
            self.animations = {
                "right": [horror_img],
                "left": [py.transform.flip(horror_img, True, False)],
                "up": [horror_img],
                "down": [horror_img],
                "death": [horror_img, empty] * 6
            }
        except FileNotFoundError:
            print("Warning: assets/horror/player.png not found. Using default.")


class HorrorGhost(Ghost):
    """Ghost entity designed specifically for Nightmare Mode."""
    
    def __init__(self, start_pos: Tuple[int, int], color: str, asset_path: str) -> None:
        """Initialize the horror ghost with specific asset paths."""
        super().__init__(start_pos, color)
        try:
            ghost_img = py.image.load(asset_path).convert_alpha()
            square_size = 48
            ghost_img = py.transform.scale(ghost_img, (square_size, square_size))
            self.animations = {
                self.original_color: {
                    "right": [ghost_img],
                    "left": [py.transform.flip(ghost_img, True, False)],
                    "up": [ghost_img],
                    "down": [ghost_img],
                    "death": [ghost_img]
                }
            }
        except FileNotFoundError:
            print(f"Warning: {asset_path} not found.")


class LevelBuilder:
    """Level builder tailored for Nightmare Mode with robust spawning."""
    
    def __init__(self, data: JsonParser, cur_level: int) -> None:
        """Initialize the maze and entity positions."""
        self.data = data
        self.cur_level = cur_level
        self.highscore_filename = data.highscore_filename
        self.level = data.level
        self.lives = data.lives
        self.pacgum = data.pacgum
        self.points_per_ghost = data.points_per_ghost
        self.points_per_super_pacgum = data.points_per_super_pacgum
        self.points_per_pacgum = data.points_per_pacgum
        self.level_max_time = data.level_max_time
        
        safe_index = min(cur_level, len(data.level) - 1)
        self.width: int = data.level[safe_index].width
        self.height: int = data.level[safe_index].height
        self.center: Tuple[int, int] = (self.width // 2, self.height // 2)
        
        self.ghost_positions: List[Tuple[int, int]] = []
        self.superpacgum_spots: List[Tuple[int, int]] = []
        self.pacgum_spots: List[Tuple[int, int]] = []
        self.seed = data.seed
        
        try:
            seed = 42 if cur_level == 0 else random.randint(0, 99999)
            self.maze = MazeGenerator(
                size=(self.width, self.height), perfect=False, seed=seed
            )
        except Exception as e:
            print(f"Warning: Maze generation failed: {e}")
            self.maze = MazeGenerator(perfect=False)

        x, y = self.width // 2, self.height // 2
        if self.maze._maze[y][x] == 15:
            for dy in [-1, 1, -2, 2]:
                if self.maze._maze[y + dy][x] != 15:
                    y += dy
                    break
        self.center = (x, y)
        self.set_superpacgum()
        self.set_pacgum()
        self.set_ghosts()

    def set_pacgum(self) -> None:
        """Distribute pacgums randomly across valid corridors."""
        forbidden_spots = set(self.superpacgum_spots)
        forbidden_spots.add(self.center)
        for y, row in enumerate(self.maze._maze):
            for x, tile in enumerate(row):
                if (x, y) not in forbidden_spots and tile != 15:
                    if random.randint(1, 100) <= 80:
                        self.pacgum_spots.append((x, y))

    def _find_nearest_open_cell(self, x: int, y: int) -> Tuple[int, int]:
        """Find the nearest open cell to prevent entities from spawning in walls."""
        max_radius = max(self.width, self.height)
        for radius in range(1, max_radius):
            for dy in range(-radius, radius + 1):
                for dx in range(-radius, radius + 1):
                    if max(abs(dx), abs(dy)) != radius:
                        continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < self.width and 0 <= ny < self.height:
                        if self.maze._maze[ny][nx] != 15:
                            return (nx, ny)
        return (x, y)

    def set_ghosts(self) -> List[Tuple[int, int]]:
        """Set ghost spawn locations, falling back to open cells if trapped."""
        corners = [
            (0, 0),
            (self.width - 1, 0),
            (0, self.height - 1),
            (self.width - 1, self.height - 1),
        ]
        safe_positions = []
        for cx, cy in corners:
            x, y = cx, cy
            if self.maze._maze[y][x] == 15:
                x, y = self._find_nearest_open_cell(x, y)
            safe_positions.append((x, y))
        self.ghost_positions = safe_positions
        return safe_positions

    def set_superpacgum(self) -> None:
        """Place super pacgums in the four corners."""
        top_left: Tuple[int, int] = (0, 0)
        top_right: Tuple[int, int] = (0, self.height - 1)
        bottom_left: Tuple[int, int] = (self.width - 1, 0)
        bottom_right: Tuple[int, int] = (self.width - 1, self.height - 1)
        self.superpacgum_spots.extend(
            [top_left, top_right, bottom_left, bottom_right]
        )


class Render:
    """Rendering engine specifically handling Nightmare Mode logic and visuals."""
    
    def __init__(self, parser: JsonParser, levelbuilder: LevelBuilder) -> None:
        """Initialize Nightmare Mode engine, UI, and audio components."""
        self.parser = parser
        self.levelbuilder = levelbuilder

        py.init()
        self.screen = py.display.set_mode((1800, 800))
        py.display.set_caption("NIGHTMARE MODE")
        self.clock = py.time.Clock()
        self.font = py.font.Font("Minecraft.ttf", 48)

        self.game_state = "MAIN_MENU"
        self.menu_selected_index = 0
        self.player_name = ""
        self.playing = False
        self.remaining_time = self.levelbuilder.level_max_time
        self.timer_counter = 0
        self.ghost_move_counter = 0
        self.move_dir = "left"
        self.zoom = 1.0
        self.pen: Tuple[int, int] = (0, 0)
        self.dragging = False

        self.shake_intensity = 0.0

        hud_height = 60
        available_width = self.screen.get_width()
        available_height = self.screen.get_height() - hud_height
        self.dynamic_scale = min(
            available_width // self.levelbuilder.width,
            available_height // self.levelbuilder.height
        )
        maze_px_width = self.levelbuilder.width * self.dynamic_scale
        maze_px_height = self.levelbuilder.height * self.dynamic_scale
        self.start_x = (available_width - maze_px_width) // 2
        self.start_y = ((available_height - maze_px_height) // 2) + hud_height

        self.levelbuilder.set_pacgum()
        self.levelbuilder.set_superpacgum()
        self.levelbuilder.set_ghosts()

        self.ghost: List[HorrorGhost] = []
        self.colors = ["red", "pink", "cyan", "orange"]
        for idx, pos in enumerate(self.levelbuilder.ghost_positions):
            asset_path = HORROR_GHOST_ASSETS[idx % len(HORROR_GHOST_ASSETS)]
            self.ghost.append(HorrorGhost(pos, self.colors[idx], asset_path))

        self.player = HorrorPlayer(
            self.levelbuilder.center,
            self.levelbuilder.lives, 
            levelbuilder, 
            self.ghost
        )

        self.light_radius = max(170, int(self.dynamic_scale * 3.5))
        self.light_mask = self._build_light_mask(self.light_radius)
        self.glow_mask = self._build_glow_mask(self.light_radius)
        self._fog_base = py.Surface(self.screen.get_size(), py.SRCALPHA)
        self._fog_base.fill((0, 0, 0, 255))
        self.player_center_px: Tuple[int, int] = (
            self.screen.get_width() // 2, self.screen.get_height() // 2
        )

        self.music_enabled = False
        self._current_music = ""
        self._go_played = False
        
        try:
            py.mixer.init()
            self.music_enabled = True
        except Exception:
            print("Warning: Audio device not available. Running in silent mode.")

        def load_sound(path: str, volume: float) -> Any:
            """Safely load a sound file or return a dummy sound."""
            try:
                snd = py.mixer.Sound(path)
                snd.set_volume(volume)
                return snd
            except Exception:
                return _DummySound()

        self.snd_eat = load_sound("assets/horror/sounds/eat_crunch.mp3", 0.9)
        self.snd_die = load_sound("assets/horror/sounds/player_die.mp3", 0.9)
        self.snd_ghost_eat = load_sound("assets/horror/sounds/ghost_scream.mp3", 0.9)
        self.snd_heartbeat_fast = load_sound("assets/horror/sounds/heartbeat_fast.mp3", 0.9)
        self.snd_heartbeat_slow = load_sound("assets/horror/sounds/heartbeat_slow.mp3", 0.9)
        self.snd_glitch = load_sound("assets/horror/sounds/glitch.mp3", 0.9)
        self.snd_game_over = load_sound("assets/horror/sounds/game_over.mp3", 0.9)

    def _play_music(self, path: str) -> None:
        """Play looping background music if enabled."""
        if not self.music_enabled or self._current_music == path:
            return
        try:
            py.mixer.music.load(path)
            py.mixer.music.set_volume(0.4)
            py.mixer.music.play(-1)
            self._current_music = path
        except Exception:
            pass

    def _stop_music(self) -> None:
        """Stop background music."""
        if not self.music_enabled:
            return
        try:
            py.mixer.music.stop()
            self._current_music = ""
        except Exception:
            pass

    def _build_light_mask(self, radius: int) -> py.Surface:
        """Generate a radial gradient mask for the fog of war."""
        size = radius * 2
        light = py.Surface((size * 2, size * 2), py.SRCALPHA)
        light.fill((0, 0, 0, 0))
        steps = 40
        for i in range(steps + 1):
            t = i / steps
            r = int(radius * (1.5 - t))
            alpha = int(255 * (t ** 1.4))
            if r <= 0:
                py.draw.circle(light, (0, 0, 0, 255), (radius, radius), 2)
                break
            py.draw.circle(light, (0, 0, 0, alpha), (radius, radius), r)
        return light

    def _build_glow_mask(self, radius: int) -> py.Surface:
        """Generate a warm glow additive mask."""
        size = radius * 2
        glow = py.Surface((size, size))
        glow.fill((0, 0, 0))
        steps = 40
        for i in range(steps + 1):
            t = i / steps
            r = int(radius * (1.0 - t))
            s = t ** 1.8
            col = (int(120 * s), int(95 * s), int(50 * s))
            if r <= 0:
                py.draw.circle(glow, col, (radius, radius), 2)
                break
            py.draw.circle(glow, col, (radius, radius), r)
        return glow

    def world_to_screen(self, x: int, y: int) -> Tuple[int, int]:
        """Convert maze coordinates to screen pixels including shake effects."""
        shake = int(self.shake_intensity)
        if shake > 0:
            shake_x = random.randint(-shake, shake)
            shake_y = random.randint(-shake, shake)
        else:
            shake_x = 0
            shake_y = 0
            
        screen_x = int(self.pen[0] + self.start_x + (x * self.zoom * self.dynamic_scale)) + shake_x
        screen_y = int(self.pen[1] + self.start_y + (y * self.zoom * self.dynamic_scale)) + shake_y
        return (screen_x, screen_y)

    def draw_maze(self) -> None:
        """Render the dark, bloody version of the maze walls."""
        square_size = int(self.dynamic_scale * self.zoom)
        wall_color = (60, 0, 0)
        block_color = (20, 0, 0)
        for y, row in enumerate(self.levelbuilder.maze._maze):
            for x, tile in enumerate(row):
                screen_x, screen_y = self.world_to_screen(x, y)
                if tile == 15:
                    py.draw.rect(self.screen, block_color, (screen_x, screen_y, square_size, square_size))
                else:
                    thickness = 2
                    if tile & 1:
                        py.draw.line(self.screen, wall_color, (screen_x, screen_y), (screen_x + square_size, screen_y), thickness)
                    if tile & 2:
                        py.draw.line(self.screen, wall_color, (screen_x + square_size, screen_y), (screen_x + square_size, screen_y + square_size), thickness)
                    if tile & 4:
                        py.draw.line(self.screen, wall_color, (screen_x, screen_y + square_size), (screen_x + square_size, screen_y + square_size), thickness)
                    if tile & 8:
                        py.draw.line(self.screen, wall_color, (screen_x, screen_y), (screen_x, screen_y + square_size), thickness)

    def draw_supergum(self) -> None:
        """Render the pacgums with grim colors."""
        square_size = int(self.dynamic_scale * self.zoom)
        for x, y in self.levelbuilder.superpacgum_spots:
            screen_x, screen_y = self.world_to_screen(x, y)
            center_x = screen_x + (square_size // 2)
            center_y = screen_y + (square_size // 2)
            radius = max(6, square_size // 4)
            py.draw.circle(self.screen, (160, 0, 0), (center_x, center_y), radius)
            
        for x, y in self.levelbuilder.pacgum_spots:
            screen_x, screen_y = self.world_to_screen(x, y)
            center_x = screen_x + (square_size // 2)
            center_y = screen_y + (square_size // 2)
            py.draw.circle(self.screen, (110, 110, 110), (center_x, center_y), 3)

    def draw_player(self) -> None:
        """Render the nightmare player entity."""
        x, y = (self.player.x, self.player.y)
        screen_x, screen_y = self.world_to_screen(x, y)
        if self.game_state == "DYING":
            current_frames = self.player.animations["death"]
        else:
            current_frames = self.player.animations[self.move_dir]
            
        current_image = current_frames[int(self.player.animation_index)]
        square_size = int(self.dynamic_scale * self.zoom)
        center_x = screen_x + (square_size // 2)
        center_y = screen_y + (square_size // 2)
        img_rect = current_image.get_rect(center=(center_x, center_y))
        self.screen.blit(current_image, img_rect)

    def draw_ghost(self) -> None:
        """Render the nightmare ghosts."""
        for ghost in self.ghost:
            x, y = (ghost.x, ghost.y)
            screen_x, screen_y = self.world_to_screen(x, y)
            if ghost.state == "EDIBLE":
                current_frames = ghost.animations[ghost.original_color]["death"]
            else:
                move_to = "right"
                if ghost.direction == (0, -1):
                    move_to = "up"
                elif ghost.direction == (0, 1):
                    move_to = "down"
                elif ghost.direction == (-1, 0):
                    move_to = "left"
                elif ghost.direction == (1, 0):
                    move_to = "right"
                current_frames = ghost.animations[ghost.original_color][move_to]
                
            current_image = current_frames[int(ghost.animation_index)]
            square_size = int(self.dynamic_scale * self.zoom)
            center_x = screen_x + (square_size // 2)
            center_y = screen_y + (square_size // 2)
            img_rect = current_image.get_rect(center=(center_x, center_y))
            self.screen.blit(current_image, img_rect)

    def draw_fog(self) -> None:
        """Render the dark fog of war with a spotlight around the player."""
        square = int(self.dynamic_scale * self.zoom)
        px, pyy = self.world_to_screen(self.player.x, self.player.y)
        cx = px + square // 2
        cy = pyy + square // 2
        self.player_center_px = (cx, cy)

        fog = self._fog_base.copy()
        fog.blit(
            self.light_mask,
            (cx - self.light_radius, cy - self.light_radius),
            special_flags=py.BLEND_RGBA_SUB
        )
        self.screen.blit(fog, (0, 0))

        self.screen.blit(
            self.glow_mask,
            (cx - self.light_radius, cy - self.light_radius),
            special_flags=py.BLEND_RGB_ADD
        )

        if random.randint(1, 100) <= 6:
            self.screen.blit(
                self.glow_mask,
                (cx - self.light_radius + random.randint(-4, 4),
                 cy - self.light_radius + random.randint(-4, 4)),
                special_flags=py.BLEND_RGB_ADD
            )

    def draw_ghost_eyes(self) -> None:
        """Render glowing red eyes for ghosts hiding in the dark."""
        square = int(self.dynamic_scale * self.zoom)
        pcx, pcy = self.player_center_px
        for ghost in self.ghost:
            if ghost.state == "RESPAWN":
                continue
            sx, sy = self.world_to_screen(ghost.x, ghost.y)
            cx = sx + square // 2
            cy = sy + square // 2
            dist = math.hypot(cx - pcx, cy - pcy)
            if dist > self.light_radius * 0.85:
                py.draw.circle(self.screen, (180, 0, 0), (cx - 6, cy - 4), 3)
                py.draw.circle(self.screen, (180, 0, 0), (cx + 6, cy - 4), 3)

    def draw_hud(self) -> None:
        """Render the Nightmare Mode HUD."""
        score_text = f"SCORE: {self.player.score}"
        lives_text = f"LIVES: {self.player.lives}"
        level_text = f"LEVEL: {self.levelbuilder.cur_level + 1}"
        time_text = f"TIME: {self.remaining_time}"
        
        s_surf = self.font.render(score_text, True, (150, 150, 150))
        l_surf = self.font.render(lives_text, True, (150, 0, 0))
        v_surf = self.font.render(level_text, True, (100, 100, 100))
        t_surf = self.font.render(
            time_text, True, (200, 0, 0) if self.remaining_time < 15 else (150, 150, 150)
        )
        
        self.screen.blit(s_surf, (20, 15))
        self.screen.blit(l_surf, (350, 15))
        self.screen.blit(v_surf, (570, 15))
        self.screen.blit(t_surf, (810, 15))
        py.draw.line(self.screen, (50, 0, 0), (0, 50), (1800, 50), 2)

    def draw_main_menu(self) -> None:
        """Render the Nightmare Mode main menu."""
        self.screen.fill((5, 0, 0))
        title_font = py.font.Font("Minecraft.ttf", 64)
        offset = random.randint(-2, 2)
        
        t1 = title_font.render("NIGHTMARE", True, (255, 0, 0))
        t2 = title_font.render("NIGHTMARE", True, (0, 255, 255))
        t3 = title_font.render("NIGHTMARE", True, (255, 255, 255))
        rect = t3.get_rect(center=(self.screen.get_width() // 2 + offset, 150))
        
        self.screen.blit(t1, (rect.x - 2, rect.y))
        self.screen.blit(t2, (rect.x + 2, rect.y))
        self.screen.blit(t3, rect)

        options = ["ENTER THE MAZE", "VIEW HIGHSCORES", "INSTRUCTIONS", "ESCAPE"]
        for idx, text in enumerate(options):
            color = (200, 0, 0) if idx == self.menu_selected_index else (80, 80, 80)
            prefix = "> " if idx == self.menu_selected_index else "  "
            opt_surf = self.font.render(prefix + text, True, color)
            opt_rect = opt_surf.get_rect(center=(self.screen.get_width() // 2, 350 + (idx * 60)))
            self.screen.blit(opt_surf, opt_rect)

    def draw_instructions(self) -> None:
        """Render the survival instructions."""
        self.screen.fill((5, 0, 0))
        self.screen.blit(self.font.render("HOW TO SURVIVE", True, (200, 0, 0)), (600, 100))
        self.screen.blit(self.font.render("ARROWS / WASD : RUN", True, (150, 150, 150)), (600, 250))
        self.screen.blit(self.font.render("SPACE : HIDE (PAUSE)", True, (150, 150, 150)), (600, 350))
        self.screen.blit(self.font.render("F1-F4 : CHEAT DEATH", True, (150, 150, 150)), (600, 450))
        self.screen.blit(self.font.render("ESC : WAKE UP", True, (100, 100, 100)), (600, 650))

    def draw_highscores(self) -> None:
        """Render the highscores (The Lost Souls)."""
        self.screen.fill((5, 0, 0))
        self.screen.blit(self.font.render("THE LOST SOULS", True, (200, 0, 0)), (600, 100))
        scores = self.load_highscores()
        y = 200
        if not scores:
            self.screen.blit(self.font.render("NO ONE ESCAPED", True, (100, 100, 100)), (600, y))
        else:
            for entry in scores:
                self.screen.blit(
                    self.font.render(f"{entry['name']} : {entry['score']}", True, (150, 150, 150)),
                    (600, y)
                )
                y += 50
        self.screen.blit(self.font.render("ESC : RETURN", True, (100, 100, 100)), (600, 750))

    def draw_pause_menu(self) -> None:
        """Render the hiding/pause menu overlay."""
        self.draw_maze()
        self.draw_supergum()
        self.draw_ghost()
        self.draw_player()
        self.draw_fog()
        self.draw_ghost_eyes()
        self.draw_hud()
        
        overlay = py.Surface(self.screen.get_size())
        overlay.set_alpha(150)
        overlay.fill((20, 0, 0))
        self.screen.blit(overlay, (0, 0))
        
        pause_font = py.font.Font("Minecraft.ttf", 64)
        p_surf = pause_font.render("HIDING...", True, (200, 0, 0))
        p_rect = p_surf.get_rect(center=(self.screen.get_width() // 2, self.screen.get_height() // 2))
        self.screen.blit(p_surf, p_rect)

    def draw_game_over(self) -> None:
        """Render the death screen."""
        self.screen.fill((10, 0, 0))
        font_64 = py.font.Font("Minecraft.ttf", 64)
        font_40 = py.font.Font("Minecraft.ttf", 40)
        font_30 = py.font.Font("Minecraft.ttf", 30)
        
        offset = random.randint(-3, 3)
        go_surf = font_64.render("YOU DIED", True, (200, 0, 0))
        go_rect = go_surf.get_rect(center=(self.screen.get_width() // 2 + offset, 300))
        self.screen.blit(go_surf, go_rect)
        
        sc_surf = font_40.render(f"SCORE: {self.player.score}", True, (150, 150, 150))
        self.screen.blit(sc_surf, sc_surf.get_rect(center=(self.screen.get_width() // 2, 400)))
        
        tn_surf = font_30.render("TYPE YOUR NAME", True, (100, 100, 100))
        self.screen.blit(tn_surf, tn_surf.get_rect(center=(self.screen.get_width() // 2, 450)))
        
        nm_surf = font_40.render(self.player_name, True, (200, 200, 200))
        self.screen.blit(nm_surf, nm_surf.get_rect(center=(self.screen.get_width() // 2, 500)))

    def draw_victory(self) -> None:
        """Render the escape (victory) screen."""
        self.screen.fill((10, 0, 0))
        font_64 = py.font.Font("Minecraft.ttf", 64)
        font_40 = py.font.Font("Minecraft.ttf", 40)
        font_30 = py.font.Font("Minecraft.ttf", 30)
        
        v_surf = font_64.render("YOU ESCAPED", True, (0, 150, 0))
        self.screen.blit(v_surf, v_surf.get_rect(center=(self.screen.get_width() // 2, 300)))
        
        sc_surf = font_40.render(f"SCORE: {self.player.score}", True, (150, 150, 150))
        self.screen.blit(sc_surf, sc_surf.get_rect(center=(self.screen.get_width() // 2, 400)))
        
        tn_surf = font_30.render("TYPE YOUR NAME", True, (100, 100, 100))
        self.screen.blit(tn_surf, tn_surf.get_rect(center=(self.screen.get_width() // 2, 450)))
        
        nm_surf = font_40.render(self.player_name, True, (200, 200, 200))
        self.screen.blit(nm_surf, nm_surf.get_rect(center=(self.screen.get_width() // 2, 500)))

    def reset_game(self) -> None:
        """Reset Nightmare Mode level progression and entities."""
        if self.levelbuilder.cur_level >= 10:
            self.game_state = "VICTORY"
        else:
            self.levelbuilder = LevelBuilder(self.parser, self.levelbuilder.cur_level)
            self.remaining_time = self.levelbuilder.level_max_time
            self.timer_counter = 0
            self.player.x, self.player.y = self.levelbuilder.center
            self.player.lives = self.levelbuilder.lives
            self.player.invincible = False
            self.player.skip = False
            self.player.levelbuilder = self.levelbuilder
            
            self.ghost.clear()
            for idx, pos in enumerate(self.levelbuilder.ghost_positions):
                asset_path = HORROR_GHOST_ASSETS[idx % len(HORROR_GHOST_ASSETS)]
                self.ghost.append(HorrorGhost(pos, self.colors[idx], asset_path))
                
            self.player.ghost = self.ghost
            self.player_name = ""
            self.shake_intensity = 0.0

    def load_highscores(self) -> List[Dict[str, Any]]:
        """Load highscores from local storage."""
        try:
            with open("highscores.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def save_highscores(self, name: str, score: int) -> None:
        """Save a new score into the top 10 local storage."""
        score_list = self.load_highscores()
        score_list.append({"name": name, "score": score})
        top10 = sorted(score_list, key=lambda x: x["score"], reverse=True)[:10]
        try:
            with open("highscores.json", "w", encoding="utf-8") as f:
                json.dump(top10, f, indent=4)
        except Exception as e:
            print(f"Error saving highscore: {e}")

    def run(self) -> None:
        """Main game loop for Nightmare Mode."""
        running = True
        while running:
            move_dir = None

            if self.shake_intensity > 0:
                self.shake_intensity = max(0.0, self.shake_intensity - 0.5)

            for event in py.event.get():
                if event.type == py.QUIT:
                    running = False
                elif event.type == py.KEYDOWN:
                    if self.game_state == "MAIN_MENU":
                        if event.key in (py.K_UP, py.K_w):
                            self.menu_selected_index = (self.menu_selected_index - 1) % 4
                            self.snd_glitch.play()
                        elif event.key in (py.K_DOWN, py.K_s):
                            self.menu_selected_index = (self.menu_selected_index + 1) % 4
                            self.snd_glitch.play()
                        elif event.key == py.K_RETURN:
                            self.snd_glitch.play()
                            if self.menu_selected_index == 0:
                                self.reset_game()
                                self.game_state = "PLAYING"
                                self.playing = True
                            elif self.menu_selected_index == 1:
                                self.game_state = "HIGHSCORES"
                            elif self.menu_selected_index == 2:
                                self.game_state = "INSTRUCTIONS"
                            elif self.menu_selected_index == 3:
                                running = False

                    elif self.game_state == "PLAYING":
                        self.playing = True
                        if event.key == py.K_SPACE:
                            self.game_state = "PAUSED"
                            self.playing = False
                        elif event.key in (py.K_UP, py.K_w):
                            move_dir = (0, -1)
                            self.move_dir = "up"
                        elif event.key in (py.K_DOWN, py.K_s):
                            move_dir = (0, 1)
                            self.move_dir = "down"
                        elif event.key in (py.K_LEFT, py.K_a):
                            move_dir = (-1, 0)
                            self.move_dir = "left"
                        elif event.key in (py.K_RIGHT, py.K_d):
                            move_dir = (1, 0)
                            self.move_dir = "right"
                            
                        if event.key == py.K_F1:
                            self.player.invincible = not self.player.invincible
                        elif event.key == py.K_F2:
                            self.player.skip = True
                        elif event.key == py.K_F3:
                            for current_ghost in self.ghost:
                                current_ghost.ghosts_frozen = not current_ghost.ghosts_frozen
                        elif event.key == py.K_F4:
                            self.player.lives += 1

                    elif self.game_state == "PAUSED":
                        if event.key == py.K_SPACE:
                            self.game_state = "PLAYING"
                            self.playing = True
                        elif event.key == py.K_ESCAPE:
                            self.game_state = "MAIN_MENU"
                            self.playing = False

                    elif self.game_state in ("INSTRUCTIONS", "HIGHSCORES"):
                        if event.key == py.K_ESCAPE:
                            self.game_state = "MAIN_MENU"
                            self.playing = False

                    elif self.game_state in ("GAME_OVER", "VICTORY"):
                        if event.key == py.K_BACKSPACE:
                            self.player_name = self.player_name[:-1]
                        elif event.key == py.K_RETURN:
                            if len(self.player_name) > 0:
                                self.save_highscores(self.player_name, self.player.score)
                                self.levelbuilder.cur_level = 0
                                self.player.score = 0
                                self.game_state = "MAIN_MENU"
                                self.player_name = ""
                            else:
                                self.game_state = "MAIN_MENU"
                        else:
                            if len(self.player_name) < 10:
                                if event.unicode.isalnum() or event.unicode == " ":
                                    self.player_name += event.unicode

            if self.game_state == "PLAYING" and self.playing:
                self.timer_counter += 1
                if self.timer_counter >= 60:
                    self.timer_counter = 0
                    self.remaining_time -= 1

                if self.remaining_time <= 0:
                    self.player.lives -= 1
                    self.remaining_time = self.levelbuilder.level_max_time
                    self.shake_intensity = 10.0

                if self.player.lives <= 0:
                    self.game_state = "GAME_OVER"

                if move_dir:
                    self.player.move(move_dir, self.levelbuilder.maze._maze)

                if self.ghost:
                    min_dist = min(
                        abs(g.x - self.player.x) + abs(g.y - self.player.y)
                        for g in self.ghost
                    )
                    if min_dist < 4 and self.timer_counter % 30 == 0:
                        self.snd_heartbeat_fast.play()
                    elif self.remaining_time < 15 and self.timer_counter % 45 == 0:
                        self.snd_heartbeat_slow.play()

                for current_ghost in self.ghost:
                    if not current_ghost.get_valid_directions(self.levelbuilder.maze._maze):
                        idx = self.ghost.index(current_ghost)
                        current_ghost.x, current_ghost.y = self.levelbuilder.ghost_positions[idx]
                        if not current_ghost.get_valid_directions(self.levelbuilder.maze._maze):
                            current_ghost.x, current_ghost.y = self.levelbuilder.center
                        current_ghost.direction = (0, 0)
                        
                    try:
                        current_ghost.update(
                            self.levelbuilder.maze._maze, (self.player.x, self.player.y)
                        )
                    except IndexError:
                        current_ghost.x, current_ghost.y = self.levelbuilder.center
                        current_ghost.direction = (0, 0)

                    dist = abs(current_ghost.x - self.player.x) + abs(current_ghost.y - self.player.y)
                    if dist > 8 and random.random() < 0.002:
                        nx = self.player.x + random.choice([-2, 2])
                        ny = self.player.y + random.choice([-2, 2])
                        if 0 <= nx < self.levelbuilder.width and 0 <= ny < self.levelbuilder.height:
                            if self.levelbuilder.maze._maze[ny][nx] != 15:
                                current_ghost.x, current_ghost.y = nx, ny
                                self.snd_glitch.play()

                    if (current_ghost.x, current_ghost.y) == (self.player.x, self.player.y):
                        if current_ghost.state == "EDIBLE":
                            current_ghost.x, current_ghost.y = current_ghost.spawn_pos
                            current_ghost.state = "RESPAWN"
                            current_ghost.respawn_timer = 5 * 60
                            self.player.score += self.levelbuilder.points_per_ghost
                            self.snd_ghost_eat.play()
                        elif current_ghost.state == "CHASE" and not self.player.invincible:
                            self.game_state = "DYING"
                            self.player.animation_index = 0.0
                            self.shake_intensity = 20.0
                            self.snd_die.play()

            if self.game_state == "MAIN_MENU":
                self._go_played = False
                self._play_music(SND_WIND)
            elif self.game_state == "PLAYING":
                self._play_music(SND_DRONE)
            elif self.game_state == "GAME_OVER":
                if not self._go_played:
                    self._go_played = True
                    self._stop_music()
                    self.snd_game_over.play()
            elif self.game_state == "VICTORY":
                self._stop_music()

            self.screen.fill((0, 0, 0))

            if self.game_state == "MAIN_MENU":
                self.draw_main_menu()
            elif self.game_state == "PLAYING":
                self.draw_maze()
                self.draw_supergum()
                self.draw_ghost()
                self.draw_player()
                self.draw_fog()
                self.draw_ghost_eyes()
                self.draw_hud()

                self.player.animation_index += self.player.animation_speed
                if self.player.animation_index >= len(self.player.animations[self.move_dir]):
                    self.player.animation_index = 0.0

                cond1 = self.player.skip
                cond2 = len(self.levelbuilder.superpacgum_spots) == 0
                cond3 = len(self.levelbuilder.pacgum_spots) == 0
                
                if cond1 or (cond2 and cond3):
                    self.player.skip = False
                    self.levelbuilder.cur_level += 1
                    self.reset_game()
                else:
                    dots_before = len(self.levelbuilder.pacgum_spots) + len(self.levelbuilder.superpacgum_spots)
                    self.player.eat_dots()
                    dots_after = len(self.levelbuilder.pacgum_spots) + len(self.levelbuilder.superpacgum_spots)
                    if dots_after < dots_before:
                        self.snd_eat.play()

            elif self.game_state == "DYING":
                self.draw_maze()
                self.draw_supergum()
                self.draw_ghost()
                self.draw_player()
                self.draw_fog()
                self.draw_hud()

                self.player.animation_index += 0.15
                if self.player.animation_index >= len(self.player.animations["death"]):
                    self.player.lives -= 1
                    self.player.x, self.player.y = self.levelbuilder.center
                    self.player.animation_index = 0.0
                    for ghost in self.ghost:
                        ghost.x, ghost.y = ghost.spawn_pos
                        ghost.state = "CHASE"
                        ghost.direction = (0, 0)
                    if self.player.lives <= 0:
                        self.game_state = "GAME_OVER"
                    else:
                        self.game_state = "PLAYING"

            elif self.game_state == "PAUSED":
                self.draw_pause_menu()
            elif self.game_state == "GAME_OVER":
                self.draw_game_over()
            elif self.game_state == "VICTORY":
                self.draw_victory()
            elif self.game_state == "INSTRUCTIONS":
                self.draw_instructions()
            elif self.game_state == "HIGHSCORES":
                self.draw_highscores()

            py.display.update()
            self.clock.tick(60)
            
        py.quit()