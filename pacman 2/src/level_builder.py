"""Module containing the level generation and rendering logic."""

import json
import random
import sys
from typing import Tuple, List, Any, Dict

from mazegenerator import MazeGenerator
from parsing import JsonParser
from player import Player
from ghost import Ghost

try:
    import pygame as py
except ImportError:
    print("Error: pygame module not found.")
    sys.exit(1)


class LevelBuilder:
    """Class responsible for generating the maze and placing entities."""

    def __init__(self, data: JsonParser, cur_level: int) -> None:
        """Initialize the level builder with configuration data."""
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
            if cur_level == 0:
                seed = 42
            else:
                seed = random.randint(0, 99999)
            self.maze = MazeGenerator(
                size=(self.width, self.height), perfect=False, seed=seed
            )
        except Exception as e:
            print(f"Maze generation error: {e}")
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
        """Distribute standard pacgums across the maze corridors."""
        forbidden_spots = set(self.superpacgum_spots)
        forbidden_spots.add(self.center)
        for y, row in enumerate(self.maze._maze):
            for x, tile in enumerate(row):
                if (x, y) not in forbidden_spots and tile != 15:
                    if random.randint(1, 100) <= 80:
                        self.pacgum_spots.append((x, y))

    def set_ghosts(self) -> List[Tuple[int, int]]:
        """Set the starting positions for the four ghosts at the corners."""
        top_left: Tuple[int, int] = (0, 0)
        top_right: Tuple[int, int] = (self.width - 1, 0)
        bottom_left: Tuple[int, int] = (0, self.height - 1)
        bottom_right: Tuple[int, int] = (self.width - 1, self.height - 1)

        self.ghost_positions = [top_left, top_right, bottom_left, bottom_right]
        return self.ghost_positions

    def set_superpacgum(self) -> None:
        """Place super pacgums in the four corners of the maze."""
        top_left: Tuple[int, int] = (0, 0)
        top_right: Tuple[int, int] = (0, self.height - 1)
        bottom_left: Tuple[int, int] = (self.width - 1, 0)
        bottom_right: Tuple[int, int] = (self.width - 1, self.height - 1)
        self.superpacgum_spots.extend(
            [top_left, top_right, bottom_left, bottom_right]
        )


class Render:
    """Class handling the game loop, rendering, and game state updates."""

    def __init__(self, parser: JsonParser, levelbuilder: LevelBuilder) -> None:
        """Initialize the Pygame rendering engine and game state."""
        self.parser = parser
        self.levelbuilder = levelbuilder
        
        py.init()
        self.screen = py.display.set_mode((1800, 800))
        py.display.set_caption("Pac-Man")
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
        self.pen: Tuple[int, int] = (0, 0)
        self.dragging = False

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
        
        images = {
            "red": "assets/normal/ghosts/blinky.png",
            "pink": "assets/normal/ghosts/pinky.png",
            "cyan": "assets/normal/ghosts/inky.png",
            "orange": "assets/normal/ghosts/clyde.png",
            "blue": "assets/normal/ghosts/blue_ghost.png"
        }
        self.ghost: List[Ghost] = []
        self.colors = ["red", "pink", "cyan", "orange"]
        for idx, pos in enumerate(self.levelbuilder.ghost_positions):
            self.ghost.append(Ghost(pos, self.colors[idx]))
        
        square_size = int(self.dynamic_scale) * 0.8
        self.ghost_surfaces: Dict[str, py.Surface] = {}
        for color_name, path in images.items():
            loaded_img = py.image.load(path).convert_alpha()
            self.ghost_surfaces[color_name] = py.transform.scale(
                loaded_img, (int(square_size), int(square_size))
            )

        self.pac_man_dir: Dict[str, py.Surface] = {
            "right": py.transform.scale(
                py.image.load("assets/normal/right.png").convert_alpha(),
                (int(square_size), int(square_size))
            ),
            "up": py.transform.scale(
                py.image.load("assets/normal/up.png").convert_alpha(),
                (int(square_size), int(square_size))
            ),
            "left": py.transform.scale(
                py.image.load("assets/normal/left.png").convert_alpha(),
                (int(square_size), int(square_size))
            ),
            "down": py.transform.scale(
                py.image.load("assets/normal/down.png").convert_alpha(),
                (int(square_size), int(square_size))
            )
        }
        
        self.player = Player(
            (self.levelbuilder.center[0], self.levelbuilder.center[1]), 
            self.levelbuilder.lives, 
            self.levelbuilder, 
            self.ghost
        )

    def world_to_screen(self, x: int, y: int) -> Tuple[int, int]:
        """Convert grid coordinates to screen pixel coordinates."""
        screen_x = int(self.pen[0] + self.start_x + (x * self.dynamic_scale))
        screen_y = int(self.pen[1] + self.start_y + (y * self.dynamic_scale))
        return (screen_x, screen_y)

    def draw_maze(self) -> None:
        """Render the maze walls based on bitwise grid values."""
        square_size = int(self.dynamic_scale)
        for y, row in enumerate(self.levelbuilder.maze._maze):
            for x, tile in enumerate(row):
                screen_x, screen_y = self.world_to_screen(x, y)
                
                if tile == 15:
                    py.draw.rect(
                        self.screen, "blue",
                        (screen_x, screen_y, square_size, square_size)
                    )
                else:
                    thickness = 2
                    if tile & 1:
                        py.draw.line(self.screen, "blue", (screen_x, screen_y), (screen_x + square_size, screen_y), thickness)
                    if tile & 2:
                        py.draw.line(self.screen, "blue", (screen_x + square_size, screen_y), (screen_x + square_size, screen_y + square_size), thickness)
                    if tile & 4:
                        py.draw.line(self.screen, "blue", (screen_x, screen_y + square_size), (screen_x + square_size, screen_y + square_size), thickness)
                    if tile & 8:
                        py.draw.line(self.screen, "blue", (screen_x, screen_y), (screen_x, screen_y + square_size), thickness)

    def draw_supergum(self) -> None:
        """Render both standard pacgums and super pacgums."""
        square_size = int(self.dynamic_scale)
        for x, y in self.levelbuilder.superpacgum_spots:
            screen_x, screen_y = self.world_to_screen(x, y)
            center_x = screen_x + (square_size // 2)
            center_y = screen_y + (square_size // 2)
            radius = max(6, square_size // 4)
            py.draw.circle(self.screen, "yellow", (center_x, center_y), radius)
        
        for x, y in self.levelbuilder.pacgum_spots:
            screen_x, screen_y = self.world_to_screen(x, y)
            center_x = screen_x + (square_size // 2)
            center_y = screen_y + (square_size // 2)
            py.draw.circle(self.screen, "white", (center_x, center_y), 3)

    def draw_player(self) -> None:
        """Render the player sprite centered on their current tile."""
        x, y = (self.player.x, self.player.y)
        screen_x, screen_y = self.world_to_screen(x, y)

        if self.game_state == "DYING":
            current_frames = self.player.animations["death"]
        else:
            current_frames = self.player.animations[self.move_dir]
        
        current_image = current_frames[int(self.player.animation_index)]
        current_image.set_colorkey((0, 0, 0))

        square_size = int(self.dynamic_scale)
        center_x = screen_x + (square_size // 2)
        center_y = screen_y + (square_size // 2)
        
        img_rect = current_image.get_rect(center=(center_x, center_y))
        self.screen.blit(current_image, img_rect)

    def draw_ghost(self) -> None:
        """Render all ghost sprites based on their current state."""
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
            current_image.set_colorkey((0, 0, 0))
            
            square_size = int(self.dynamic_scale)
            center_x = screen_x + (square_size // 2)
            center_y = screen_y + (square_size // 2)
            
            img_rect = current_image.get_rect(center=(center_x, center_y))
            self.screen.blit(current_image, img_rect)

    def draw_hud(self) -> None:
        """Render the Heads-Up Display showing score, lives, level, and time."""
        score_text = f"SCORE: {self.player.score}"
        lives_text = f"LIVES: {self.player.lives}"
        level_text = f"LEVEL: {self.levelbuilder.cur_level + 1}"
        time_text  = f"TIME: {self.remaining_time}"

        s_surf = self.font.render(score_text, True, "white")
        l_surf = self.font.render(lives_text, True, "yellow")
        v_surf = self.font.render(level_text, True, "cyan")
        t_surf = self.font.render(
            time_text, True, "red" if self.remaining_time < 15 else "white"
        )

        self.screen.blit(s_surf, (20, 15))
        self.screen.blit(l_surf, (250 + 100, 15))
        self.screen.blit(v_surf, (450 + 120, 15))
        self.screen.blit(t_surf, (650 + 160, 15))
        py.draw.line(self.screen, "blue", (0, 50), (1024, 50), 2)

    def draw_instructions(self) -> None:
        """Render the instructions screen."""
        self.screen.fill("black")
        self.screen.blit(self.font.render("INSTRUCTIONS", True, "yellow"), (600, 100))
        self.screen.blit(self.font.render("ARROWS / WASD : MOVE", True, "white"), (600, 250))
        self.screen.blit(self.font.render("SPACE : PAUSE", True, "white"), (600, 350))
        self.screen.blit(self.font.render("F1-F4 : CHEATS", True, "white"), (600, 450))
        self.screen.blit(self.font.render("ESC : RETURN", True, "cyan"), (600, 650))

    def draw_highscores(self) -> None:
        """Render the highscores screen."""
        self.screen.fill("black")
        self.screen.blit(self.font.render("TOP 10 HIGHSCORES", True, "yellow"), (600, 100))
        
        scores = self.load_highscores()
        y = 200
        
        if not scores:
            self.screen.blit(self.font.render("NO SCORES", True, "white"), (600, y))
        else:
            for entry in scores:
                self.screen.blit(
                    self.font.render(f"{entry['name']} : {entry['score']}", True, "white"), 
                    (600, y)
                )
                y += 50
                
        self.screen.blit(self.font.render("ESC : RETURN", True, "cyan"), (600, 750))

    def draw_main_menu(self) -> None:
        """Render the main menu screen."""
        self.screen.fill("black")
        
        title_font = py.font.Font("Minecraft.ttf", 64)
        title_surf = title_font.render("PAC-MAN", True, "yellow")
        title_rect = title_surf.get_rect(center=(self.screen.get_width() // 2, 150))
        self.screen.blit(title_surf, title_rect)

        options = ["START GAME", "VIEW HIGHSCORES", "INSTRUCTIONS", "EXIT"]
        for idx, text in enumerate(options):
            color = "yellow" if idx == self.menu_selected_index else "white"
            prefix = "> " if idx == self.menu_selected_index else "  "
            opt_surf = self.font.render(prefix + text, True, color)
            opt_rect = opt_surf.get_rect(center=(self.screen.get_width() // 2, 350 + (idx * 60)))
            self.screen.blit(opt_surf, opt_rect)
            
        hint_surf = self.font.render("USE UP/DOWN ARROWS AND ENTER", True, "cyan")
        hint_rect = hint_surf.get_rect(center=(self.screen.get_width() // 2, self.screen.get_height() - 80))
        self.screen.blit(hint_surf, hint_rect)
        
    def draw_pause_menu(self) -> None:
        """Render the pause menu overlaid on the game screen."""
        self.draw_maze()
        self.draw_supergum()
        self.draw_player()
        self.draw_ghost()
        self.draw_hud()

        overlay = py.Surface((self.screen.get_width(), self.screen.get_height()))
        overlay.set_alpha(150)
        overlay.fill("black")
        self.screen.blit(overlay, (0, 0))

        box_height = 20 + 200
        box_y = (self.screen.get_height() - box_height) // 2
        pause_font = py.font.Font("Minecraft.ttf", 64)
        p_surf = pause_font.render("PAUSED", True, "white")
        p_rect = p_surf.get_rect(center=(self.screen.get_width() // 2, box_y + 60))
        self.screen.blit(p_surf, p_rect)

    def draw_game_over(self) -> None:
        """Render the game over screen allowing score submission."""
        self.draw_maze()
        self.draw_supergum()
        self.draw_player()
        self.draw_ghost()
        self.draw_hud()
        
        overlay = py.Surface((self.screen.get_width(), self.screen.get_height()))
        overlay.set_alpha(150)
        overlay.fill("black")
        self.screen.blit(overlay, (0, 0))

        box_height = 20 + 200
        box_y = (self.screen.get_height() - box_height) // 2
        
        font_64 = py.font.Font("Minecraft.ttf", 64)
        font_40 = py.font.Font("Minecraft.ttf", 40)
        font_30 = py.font.Font("Minecraft.ttf", 30)
        
        go_surf = font_64.render("GAME OVER", True, "red")
        self.screen.blit(go_surf, go_surf.get_rect(center=(self.screen.get_width() // 2, box_y + 60)))
        
        score_surf = font_40.render(f"YOUR SCORE: {self.player.score}", True, "white")
        self.screen.blit(score_surf, score_surf.get_rect(center=(self.screen.get_width() // 2, box_y + 130)))
        
        prompt_surf = font_30.render("TYPE YOUR NAME", True, "white")
        self.screen.blit(prompt_surf, prompt_surf.get_rect(center=(self.screen.get_width() // 2, box_y + 170)))
        
        name_surf = font_40.render(self.player_name, True, "white")
        self.screen.blit(name_surf, name_surf.get_rect(center=(self.screen.get_width() // 2, box_y + 200)))

    def draw_victory(self) -> None:
        """Render the victory screen allowing score submission."""
        self.draw_maze()
        self.draw_supergum()
        self.draw_player()
        self.draw_ghost()
        self.draw_hud()

        overlay = py.Surface((self.screen.get_width(), self.screen.get_height()))
        overlay.set_alpha(150)
        overlay.fill("black")
        self.screen.blit(overlay, (0, 0))

        box_height = 20 + 200
        box_y = (self.screen.get_height() - box_height) // 2
        
        font_64 = py.font.Font("Minecraft.ttf", 64)
        font_40 = py.font.Font("Minecraft.ttf", 40)
        font_30 = py.font.Font("Minecraft.ttf", 30)

        v_surf = font_64.render("VICTORY", True, "green")
        self.screen.blit(v_surf, v_surf.get_rect(center=(self.screen.get_width() // 2, box_y + 60)))
        
        score_surf = font_40.render(f"YOUR SCORE: {self.player.score}", True, "white")
        self.screen.blit(score_surf, score_surf.get_rect(center=(self.screen.get_width() // 2, box_y + 130)))
        
        prompt_surf = font_30.render("TYPE YOUR NAME", True, "white")
        self.screen.blit(prompt_surf, prompt_surf.get_rect(center=(self.screen.get_width() // 2, box_y + 170)))
        
        name_surf = font_40.render(self.player_name, True, "white")
        self.screen.blit(name_surf, name_surf.get_rect(center=(self.screen.get_width() // 2, box_y + 200)))

    def reset_game(self) -> None:
        """Reset the game state to start a new game or progress to the next level."""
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
                self.ghost.append(Ghost(pos, self.colors[idx]))
            self.player.ghost = self.ghost
            self.player_name = ""

    def load_highscores(self) -> List[Dict[str, Any]]:
        """Read and return the highscores from the local JSON file."""
        try:
            with open("highscores.json", "r", encoding="utf-8") as f:
                highscores = json.load(f)
                return highscores
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def save_highscores(self, name: str, score: int) -> None:
        """Append a new highscore, sort the list, and save the top 10."""
        score_list = self.load_highscores()
        score_list.append({"name": name, "score": score})
        top10 = sorted(score_list, key=lambda x: x["score"], reverse=True)[:10]
        try:
            with open("highscores.json", "w", encoding="utf-8") as f:
                json.dump(top10, f, indent=4)
        except Exception as e:
            print(f"Error saving highscores: {e}")
                
    def run(self) -> None:
        """Main loop handling events, game logic, and rendering."""
        running = True
        while running:
            move_dir = None
            
            for event in py.event.get():
                if event.type == py.QUIT:
                    running = False
                    
                elif event.type == py.KEYDOWN:
                    if self.game_state == "MAIN_MENU":
                        if event.key in (py.K_UP, py.K_w):
                            self.menu_selected_index = (self.menu_selected_index - 1) % 4
                        elif event.key in (py.K_DOWN, py.K_s):
                            self.menu_selected_index = (self.menu_selected_index + 1) % 4
                        elif event.key == py.K_RETURN:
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
                    
                if self.player.lives <= 0:
                    self.game_state = "GAME_OVER"
                    
                if move_dir:
                    self.player.move(move_dir, self.levelbuilder.maze._maze)
                    
                for ghost in self.ghost:
                    ghost.update(self.levelbuilder.maze._maze, (self.player.x, self.player.y))
                    if (ghost.x, ghost.y) == (self.player.x, self.player.y):
                        if ghost.state == "EDIBLE":
                            ghost.x, ghost.y = ghost.spawn_pos
                            ghost.state = "RESPAWN"
                            ghost.respawn_timer = 5 * 60
                            self.player.score += self.levelbuilder.points_per_ghost
                        elif ghost.state == "CHASE" and not self.player.invincible:
                            self.game_state = "DYING"
                            self.player.animation_index = 0.0

            self.screen.fill("black")
            
            if self.game_state == "MAIN_MENU":
                self.draw_main_menu()
                
            elif self.game_state == "PLAYING":
                self.draw_maze()
                self.draw_supergum()
                self.draw_player()
                self.draw_ghost()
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
                    self.player.eat_dots()

            elif self.game_state == "DYING":
                self.draw_maze()
                self.draw_supergum()
                self.draw_ghost()
                self.draw_player()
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