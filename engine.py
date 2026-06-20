import pygame
import random
import os
import json
from config import Config
from themes import ThemeEngine
from audio import SoundEngine
from leaderboard import Leaderboard
from game_objects import Snake, Food, MovingPrey, Portal, Obstacle, ParticleSystem
from ai import AISnake

class GameEngine:
    def __init__(self):
        pygame.init()
        self.config = Config()
        self.themes = ThemeEngine(self.config)
        self.audio = SoundEngine(self.config)
        self.leaderboard = Leaderboard()
        self.particles = ParticleSystem()
        
        self.screen = pygame.display.set_mode((self.config.width, self.config.height))
        pygame.display.set_caption("Snake Reimagined")
        
        self.clock = pygame.time.Clock()
        self.running = True
        self.state = "MENU"  # MENU, GAME, PAUSED, GAME_OVER, LEADERBOARD, SETTINGS, MODE_SELECT, SETUP_SELECT, NAME_INPUT
        
        # Game State Variables
        self.game_mode = "Classic"    # Classic, Time Attack, Survival
        self.player_setup = "1 Player"  # 1 Player, Co-op, Versus, Player vs AI
        
        self.snakes = []
        self.foods = []
        self.portals = []
        self.obstacles = []
        
        self.score = 0
        self.score_p2 = 0 # For versus/co-op
        self.game_time_left = 60.0  # For Time Attack (seconds)
        self.hunger_bar = 100.0     # For Survival
        
        # Menu variables
        self.menu_selection = 0
        self.input_name = ""
        self.active_leaderboard_mode = "Classic"
        self.last_score_saved = False
        
        # Timestep accumulator
        self.logic_accumulator = 0.0
        self.time_tick = 0
        
        # Sound playback delay
        self.turn_sound_cooldown = 0
        
        # Load font
        self.font_large = pygame.font.SysFont("Arial", 48, bold=True)
        self.font_medium = pygame.font.SysFont("Arial", 28, bold=True)
        self.font_small = pygame.font.SysFont("Arial", 18)

    def start_new_game(self):
        bs = self.config.block_size
        self.snakes = []
        self.foods = []
        self.portals = []
        self.obstacles = []
        self.particles = ParticleSystem()
        
        self.score = 0
        self.score_p2 = 0
        self.game_time_left = 60.0
        self.hunger_bar = 100.0
        self.logic_accumulator = 0.0
        self.time_tick = 0
        self.last_score_saved = False
        
        # 1. Setup Snakes based on Mode
        if self.player_setup == "1 Player":
            self.snakes.append(Snake((100, 300), "right", 0, bs))
        elif self.player_setup == "Co-op":
            # Two snakes working together
            self.snakes.append(Snake((100, 200), "right", 0, bs))
            self.snakes.append(Snake((100, 400), "right", 1, bs))
        elif self.player_setup == "Versus":
            # Two snakes competing (Tron style)
            self.snakes.append(Snake((100, 300), "right", 0, bs))
            self.snakes.append(Snake((700, 300), "left", 1, bs))
        elif self.player_setup == "Player vs AI":
            # Player vs computer AI
            self.snakes.append(Snake((100, 200), "right", 0, bs))
            self.snakes.append(AISnake((700, 400), "left", 2, bs))
            
        # 2. Setup Portals
        # A pair of portals in the center area
        self.portals.append(Portal(bs * 5, bs * 15, self.config.width - bs * 6, bs * 15))
        
        # 3. Setup Obstacles
        # Let's add some static blocks
        # Upper wall partition
        for i in range(12, 28):
            self.obstacles.append(Obstacle(i * bs, 6 * bs))
        # Lower wall partition
        for i in range(12, 28):
            self.obstacles.append(Obstacle(i * bs, self.config.height - 7 * bs))
            
        # 4. Spawn initial food
        self.spawn_food("standard")
        self.spawn_food("standard")
        self.spawn_food("rotten")
        
        # Start Music
        self.audio.play_bgm("normal")
        self.state = "GAME"

    def spawn_food(self, food_type):
        bs = self.config.block_size
        max_x = (self.config.width // bs) - 1
        max_y = (self.config.height // bs) - 1
        
        # Collect all occupied cells
        occupied = set()
        for snake in self.snakes:
            for seg in snake.segments:
                occupied.add((seg[0], seg[1]))
        for f in self.foods:
            occupied.add((f.x, f.y))
        for obs in self.obstacles:
            occupied.add((obs.x, obs.y))
        for port in self.portals:
            occupied.add((port.pos_orange[0], port.pos_orange[1]))
            occupied.add((port.pos_blue[0], port.pos_blue[1]))
            
        # Try to find empty spot
        attempts = 0
        while attempts < 100:
            rx = random.randint(0, max_x) * bs
            ry = random.randint(0, max_y) * bs
            if (rx, ry) not in occupied:
                if food_type == "prey":
                    self.foods.append(MovingPrey(rx, ry, bs))
                else:
                    self.foods.append(Food(rx, ry, food_type))
                return
            attempts += 1

    def save_game_state(self):
        # Serialize current game state
        state_data = {
            "game_mode": self.game_mode,
            "player_setup": self.player_setup,
            "score": self.score,
            "score_p2": self.score_p2,
            "game_time_left": self.game_time_left,
            "hunger_bar": self.hunger_bar,
            "snakes": [
                {
                    "id": s.snake_id,
                    "is_ai": isinstance(s, AISnake),
                    "segments": s.segments,
                    "prev_segments": s.prev_segments,
                    "direction": s.direction,
                    "growth_left": s.growth_left,
                    "alive": s.alive,
                    "timers": {
                        "speed_boost": s.speed_boost_timer,
                        "slow_motion": s.slow_motion_timer,
                        "shield": s.shield_timer,
                        "double_points": s.double_points_timer
                    }
                } for s in self.snakes
            ],
            "foods": [{"x": f.x, "y": f.y, "type": f.type, "life": getattr(f, 'life_timer', 0)} for f in self.foods],
            "obstacles": [{"x": o.x, "y": o.y, "moving": o.is_moving} for o in self.obstacles],
            "portals": [{"o": p.pos_orange, "b": p.pos_blue} for p in self.portals]
        }
        
        try:
            with open("save_game.json", "w") as f:
                json.dump(state_data, f, indent=4)
        except Exception as e:
            print(f"Error saving game state: {e}")

    def load_game_state(self):
        if not os.path.exists("save_game.json"):
            return False
            
        try:
            with open("save_game.json", "r") as f:
                data = json.load(f)
                
            self.game_mode = data.get("game_mode", "Classic")
            self.player_setup = data.get("player_setup", "1 Player")
            self.score = data.get("score", 0)
            self.score_p2 = data.get("score_p2", 0)
            self.game_time_left = data.get("game_time_left", 60.0)
            self.hunger_bar = data.get("hunger_bar", 100.0)
            
            bs = self.config.block_size
            self.snakes = []
            for s_data in data["snakes"]:
                is_ai = s_data.get("is_ai", False)
                if is_ai:
                    s = AISnake(s_data["segments"][0], s_data["direction"], s_data["id"], bs)
                else:
                    s = Snake(s_data["segments"][0], s_data["direction"], s_data["id"], bs)
                    
                s.segments = s_data["segments"]
                s.prev_segments = s_data["prev_segments"]
                s.growth_left = s_data["growth_left"]
                s.alive = s_data["alive"]
                
                timers = s_data.get("timers", {})
                s.speed_boost_timer = timers.get("speed_boost", 0)
                s.slow_motion_timer = timers.get("slow_motion", 0)
                s.shield_timer = timers.get("shield", 0)
                s.double_points_timer = timers.get("double_points", 0)
                
                self.snakes.append(s)
                
            self.foods = []
            for f_data in data["foods"]:
                if f_data["type"] == "prey":
                    f = MovingPrey(f_data["x"], f_data["y"], bs)
                else:
                    f = Food(f_data["x"], f_data["y"], f_data["type"])
                f.life_timer = f_data.get("life", 0)
                self.foods.append(f)
                
            self.obstacles = []
            for o_data in data["obstacles"]:
                self.obstacles.append(Obstacle(o_data["x"], o_data["y"], o_data["moving"]))
                
            self.portals = []
            for p_data in data["portals"]:
                p = Portal(0, 0, 0, 0)
                p.pos_orange = p_data["o"]
                p.pos_blue = p_data["b"]
                self.portals.append(p)
                
            self.particles = ParticleSystem()
            self.state = "GAME"
            self.audio.play_bgm("normal")
            return True
        except Exception as e:
            print(f"Error loading game state: {e}")
            return False

    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000.0  # Limit to 60 FPS
            
            # Sound cooldown decreases frame by frame
            if self.turn_sound_cooldown > 0:
                self.turn_sound_cooldown -= 1
                
            self.handle_events()
            
            if self.state == "GAME":
                self.update_game(dt)
            elif self.state in ["MENU", "MODE_SELECT", "SETUP_SELECT", "SETTINGS", "LEADERBOARD", "GAME_OVER", "NAME_INPUT"]:
                self.update_menu()
                
            self.render()
            
        pygame.quit()

    def handle_events(self):
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                self.running = False
                
            elif event.type == pygame.KEYDOWN:
                if self.state == "GAME":
                    # Pause key
                    if event.key == pygame.K_ESCAPE or event.key == pygame.K_p:
                        self.state = "PAUSED"
                        self.audio.play_sound("click")
                        
                    # Player 1 controls (Config bindings)
                    p1_binds = self.config.p1_keys
                    if event.key == p1_binds["up"]:
                        self.snakes[0].turn("up")
                        self.play_turn_sound()
                    elif event.key == p1_binds["down"]:
                        self.snakes[0].turn("down")
                        self.play_turn_sound()
                    elif event.key == p1_binds["left"]:
                        self.snakes[0].turn("left")
                        self.play_turn_sound()
                    elif event.key == p1_binds["right"]:
                        self.snakes[0].turn("right")
                        self.play_turn_sound()
                        
                    # Player 2 controls (WASD or Config mappings) if multiplayer active
                    if len(self.snakes) > 1 and not isinstance(self.snakes[1], AISnake):
                        p2_binds = self.config.p2_keys
                        if event.key == p2_binds["up"]:
                            self.snakes[1].turn("up")
                            self.play_turn_sound()
                        elif event.key == p2_binds["down"]:
                            self.snakes[1].turn("down")
                            self.play_turn_sound()
                        elif event.key == p2_binds["left"]:
                            self.snakes[1].turn("left")
                            self.play_turn_sound()
                        elif event.key == p2_binds["right"]:
                            self.snakes[1].turn("right")
                            self.play_turn_sound()
                            
                elif self.state == "PAUSED":
                    if event.key == pygame.K_ESCAPE or event.key == pygame.K_p:
                        self.state = "GAME"
                        self.audio.play_sound("click")
                        
                elif self.state == "NAME_INPUT":
                    if event.key == pygame.K_RETURN:
                        # Save score
                        mode = self.game_mode
                        # Versus mode stores Player 1 score mainly
                        self.leaderboard.add_score(mode, self.input_name, self.score)
                        self.last_score_saved = True
                        self.state = "LEADERBOARD"
                        self.active_leaderboard_mode = mode
                        self.audio.play_sound("click")
                    elif event.key == pygame.K_BACKSPACE:
                        self.input_name = self.input_name[:-1]
                    else:
                        # Capture alphabet / numbers, limit length
                        if len(self.input_name) < 10 and event.unicode.isalnum() or event.key == pygame.K_SPACE:
                            self.input_name += event.unicode
                            self.audio.play_sound("hover")

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1: # Left click
                    self.handle_mouse_click(event.pos)

    def play_turn_sound(self):
        if self.turn_sound_cooldown <= 0:
            self.audio.play_sound("turn")
            self.turn_sound_cooldown = 4 # ticks threshold

    def handle_mouse_click(self, pos):
        mx, my = pos
        # Handle menu clicks based on active screens
        if self.state == "MENU":
            # Check Start Game button
            if 300 <= mx <= 500 and 220 <= my <= 265:
                self.audio.play_sound("click")
                self.state = "MODE_SELECT"
            # Check Load Game
            elif 300 <= mx <= 500 and 280 <= my <= 325:
                self.audio.play_sound("click")
                if self.load_game_state():
                    self.state = "GAME"
                else:
                    self.audio.play_sound("rotten")
            # Check Leaderboard
            elif 300 <= mx <= 500 and 340 <= my <= 385:
                self.audio.play_sound("click")
                self.state = "LEADERBOARD"
            # Check Settings
            elif 300 <= mx <= 500 and 400 <= my <= 445:
                self.audio.play_sound("click")
                self.state = "SETTINGS"
            # Check Quit
            elif 300 <= mx <= 500 and 460 <= my <= 505:
                self.audio.play_sound("click")
                self.running = False
                
        elif self.state == "MODE_SELECT":
            # Selection of Mode
            if 300 <= mx <= 500 and 200 <= my <= 245:
                self.audio.play_sound("click")
                self.game_mode = "Classic"
                self.state = "SETUP_SELECT"
            elif 300 <= mx <= 500 and 260 <= my <= 305:
                self.audio.play_sound("click")
                self.game_mode = "Time Attack"
                self.state = "SETUP_SELECT"
            elif 300 <= mx <= 500 and 320 <= my <= 365:
                self.audio.play_sound("click")
                self.game_mode = "Survival"
                self.state = "SETUP_SELECT"
            elif 300 <= mx <= 500 and 400 <= my <= 445:
                self.audio.play_sound("click")
                self.state = "MENU"
                
        elif self.state == "SETUP_SELECT":
            if 300 <= mx <= 500 and 180 <= my <= 220:
                self.audio.play_sound("click")
                self.player_setup = "1 Player"
                self.start_new_game()
            elif 300 <= mx <= 500 and 240 <= my <= 280:
                self.audio.play_sound("click")
                self.player_setup = "Co-op"
                self.start_new_game()
            elif 300 <= mx <= 500 and 300 <= my <= 340:
                self.audio.play_sound("click")
                self.player_setup = "Versus"
                self.start_new_game()
            elif 300 <= mx <= 500 and 360 <= my <= 400:
                self.audio.play_sound("click")
                self.player_setup = "Player vs AI"
                self.start_new_game()
            elif 300 <= mx <= 500 and 440 <= my <= 480:
                self.audio.play_sound("click")
                self.state = "MODE_SELECT"
                
        elif self.state == "PAUSED":
            # Resume
            if 300 <= mx <= 500 and 220 <= my <= 265:
                self.audio.play_sound("click")
                self.state = "GAME"
            # Save and Exit
            elif 300 <= mx <= 500 and 280 <= my <= 325:
                self.audio.play_sound("click")
                self.save_game_state()
                self.state = "MENU"
                self.audio.stop_bgm()
            # Quit
            elif 300 <= mx <= 500 and 340 <= my <= 385:
                self.audio.play_sound("click")
                self.state = "MENU"
                self.audio.stop_bgm()
                
        elif self.state == "GAME_OVER":
            # Check high score path
            if self.leaderboard.is_high_score(self.game_mode, self.score) and not self.last_score_saved:
                self.state = "NAME_INPUT"
                self.audio.play_sound("click")
            else:
                # Play again
                if 300 <= mx <= 500 and 380 <= my <= 425:
                    self.audio.play_sound("click")
                    self.start_new_game()
                # Quit to menu
                elif 300 <= mx <= 500 and 440 <= my <= 485:
                    self.audio.play_sound("click")
                    self.state = "MENU"
                    self.audio.stop_bgm()
                    
        elif self.state == "LEADERBOARD":
            # Tabs for Classic, Time Attack, Survival
            if 150 <= mx <= 280 and 150 <= my <= 185:
                self.audio.play_sound("click")
                self.active_leaderboard_mode = "Classic"
            elif 300 <= mx <= 430 and 150 <= my <= 185:
                self.audio.play_sound("click")
                self.active_leaderboard_mode = "Time Attack"
            elif 450 <= mx <= 580 and 150 <= my <= 185:
                self.audio.play_sound("click")
                self.active_leaderboard_mode = "Survival"
            # Back
            elif 300 <= mx <= 500 and 480 <= my <= 520:
                self.audio.play_sound("click")
                self.state = "MENU"
                
        elif self.state == "SETTINGS":
            # Sound Toggle
            if 480 <= mx <= 520 and 200 <= my <= 230:
                self.audio.play_sound("click")
                self.config.sound_enabled = not self.config.sound_enabled
                if self.config.sound_enabled:
                    self.audio.init_mixer()
                else:
                    self.audio.stop_bgm()
                self.config.save()
            # Theme Cycling
            elif 450 <= mx <= 580 and 250 <= my <= 280:
                self.audio.play_sound("click")
                themes = ["Classic Retro", "Cyberpunk", "Dark Mode"]
                idx = themes.index(self.config.theme)
                next_theme = themes[(idx + 1) % len(themes)]
                self.config.theme = next_theme
                self.themes.set_theme(next_theme)
                self.config.save()
            # BGM Volume
            elif 350 <= mx <= 550 and 310 <= my <= 330:
                self.audio.play_sound("click")
                val = (mx - 350) / 200.0
                self.audio.set_bgm_volume(val)
                self.config.save()
            # SFX Volume
            elif 350 <= mx <= 550 and 360 <= my <= 380:
                val = (mx - 350) / 200.0
                self.audio.set_sfx_volume(val)
                self.audio.play_sound("click")
                self.config.save()
            # Back
            elif 300 <= mx <= 500 and 440 <= my <= 480:
                self.audio.play_sound("click")
                self.state = "MENU"

    def update_game(self, dt):
        self.particles.update()
        
        # Calculate active snake speed based on multipliers
        # Base tick interval is 1.0 / base_speed
        base_speed = float(self.config.snake_speed)
        
        # Find fastest speed requirement among active players
        active_speed = base_speed
        has_speed = False
        has_slow = False
        
        for snake in self.snakes:
            if snake.alive:
                if snake.speed_boost_timer > 0:
                    has_speed = True
                if snake.slow_motion_timer > 0:
                    has_slow = True
                    
        if has_speed:
            active_speed *= 1.5
        elif has_slow:
            active_speed *= 0.6
            
        # Pitch music loop according to speeds
        if has_speed:
            self.audio.play_bgm("fast")
        elif has_slow:
            self.audio.play_bgm("slow")
        else:
            self.audio.play_bgm("normal")
            
        logic_interval = 1.0 / active_speed
        self.logic_accumulator += dt
        
        # Update Time Attack remaining seconds
        if self.game_mode == "Time Attack":
            self.game_time_left -= dt
            if self.game_time_left <= 0:
                self.game_time_left = 0
                self.trigger_game_over()
                
        # Run one or more logic steps (if delta time was very high, catch up)
        while self.logic_accumulator >= logic_interval:
            self.logic_accumulator -= logic_interval
            self.run_logic_tick()

    def run_logic_tick(self):
        self.time_tick += 1
        bs = self.config.block_size
        width, height = self.config.width, self.config.height
        
        # 1. AI Actions
        # Gather all active segments of all snakes
        all_snake_segs = []
        for snake in self.snakes:
            if snake.alive:
                all_snake_segs.extend(snake.segments)
                
        # Gather all obstacles coordinates
        obs_coords = [[o.x, o.y] for o in self.obstacles]
        
        # Update AI snake decisions
        for snake in self.snakes:
            if isinstance(snake, AISnake) and snake.alive:
                snake.decide_move(self.foods, obs_coords, all_snake_segs, width, height, wrap_around=False)
                
        # 2. Move snakes
        # Classic mode wraps around is false, co-op wrap around false, let's keep it false (borders deadly) unless shield is active
        for snake in self.snakes:
            if snake.alive:
                snake.move(width, height, wrap_around=False)
                
        # 3. Handle Portal Teleportation
        for snake in self.snakes:
            if snake.alive:
                for portal in self.portals:
                    if portal.check_teleport(snake):
                        self.audio.play_sound("turn")
                        break # Teleported
                        
        # 4. Update Obstacles
        for obs in self.obstacles:
            obs.update(bs)
            
        # 5. Decay Food & Spawns
        # Update decaying food items
        for food in list(self.foods):
            if not food.update():
                self.foods.remove(food)
                # Respawn alternative
                self.spawn_food("standard" if food.type == "standard" else "rotten")
                
        # Update Moving Prey
        snake_heads = [s.segments[0] for s in self.snakes if s.alive]
        for food in self.foods:
            if isinstance(food, MovingPrey):
                food.update_movement(snake_heads, obs_coords, width, height)
                
        # Random spawn probabilities for moving prey and powerups
        if self.time_tick % 20 == 0:
            # Spawn moving prey (limit to 1 prey at a time)
            has_prey = any(isinstance(f, MovingPrey) for f in self.foods)
            if not has_prey and random.random() < 0.15:
                self.spawn_food("prey")
                
            # Spawn random power-up if none active on screen
            has_pu = any("powerup" in f.type for f in self.foods)
            if not has_pu and random.random() < 0.20:
                p_types = ["powerup_speed", "powerup_slow", "powerup_shield", "powerup_double"]
                self.spawn_food(random.choice(p_types))
                
        # 6. Survival Mode Hunger Decay
        if self.game_mode == "Survival":
            # Drops 7 hunger points per second roughly
            # Decays per logic tick
            # standard logic rate is 10 ticks/sec, so -0.7 per tick
            self.hunger_bar -= 0.6
            if self.hunger_bar <= 0:
                self.hunger_bar = 0
                self.trigger_game_over()
                
        # 7. Check food consumption
        for snake in self.snakes:
            if not snake.alive:
                continue
                
            head = snake.segments[0]
            for food in list(self.foods):
                if head[0] == food.x and head[1] == food.y:
                    # Eat food!
                    self.foods.remove(food)
                    
                    # Point and growth multipliers
                    is_double = (snake.double_points_timer > 0)
                    score_mult = 2 if is_double else 1
                    
                    if food.type == "standard":
                        snake.add_growth(1)
                        pts = 10 * score_mult
                        self.add_points(snake.snake_id, pts)
                        self.audio.play_sound("eat")
                        self.particles.spawn_burst(food.x + bs/2, food.y + bs/2, self.themes.food_std_color)
                        self.spawn_food("standard")
                        if self.game_mode == "Time Attack":
                            self.game_time_left += 2.0
                        if self.game_mode == "Survival":
                            self.hunger_bar = min(100.0, self.hunger_bar + 20.0)
                            
                    elif food.type == "rotten":
                        snake.shrink()
                        pts = -5
                        self.add_points(snake.snake_id, pts)
                        self.audio.play_sound("rotten")
                        self.particles.spawn_burst(food.x + bs/2, food.y + bs/2, self.themes.food_rot_color)
                        self.spawn_food("rotten")
                        if self.game_mode == "Survival":
                            self.hunger_bar = max(0.0, self.hunger_bar - 15.0)
                            
                    elif food.type == "prey":
                        snake.add_growth(2)
                        pts = 25 * score_mult
                        self.add_points(snake.snake_id, pts)
                        self.audio.play_sound("eat")
                        self.particles.spawn_burst(food.x + bs/2, food.y + bs/2, self.themes.food_prey_color)
                        if self.game_mode == "Time Attack":
                            self.game_time_left += 5.0
                        if self.game_mode == "Survival":
                            self.hunger_bar = min(100.0, self.hunger_bar + 35.0)
                            
                    elif "powerup" in food.type:
                        self.audio.play_sound("powerup")
                        self.particles.spawn_burst(food.x + bs/2, food.y + bs/2, self.themes.powerup_color)
                        
                        if food.type == "powerup_speed":
                            snake.speed_boost_timer = 100
                            # Clear opposite effect
                            snake.slow_motion_timer = 0
                        elif food.type == "powerup_slow":
                            snake.slow_motion_timer = 100
                            snake.speed_boost_timer = 0
                        elif food.type == "powerup_shield":
                            snake.shield_timer = 150
                        elif food.type == "powerup_double":
                            snake.double_points_timer = 150
                            
                        if self.game_mode == "Time Attack":
                            self.game_time_left += 3.0
                        if self.game_mode == "Survival":
                            self.hunger_bar = min(100.0, self.hunger_bar + 15.0)
                            
        # 8. Check Collisions (Self, Other players, Walls, Obstacles)
        # Gather all segments for death verification
        for snake in self.snakes:
            if not snake.alive:
                continue
                
            head = snake.segments[0]
            
            # Wall Collision (Deadly if no shield)
            if head[0] < 0 or head[0] >= width or head[1] < 0 or head[1] >= height:
                if snake.shield_timer > 0:
                    # Bounce/teleport safety or wrap around.
                    # As a shield helper: clamp back into boundaries and stop shield
                    snake.shield_timer = 0
                    # Place head back inside bounds
                    head[0] = max(0, min(head[0], width - bs))
                    head[1] = max(0, min(head[1], height - bs))
                    self.audio.play_sound("rotten")
                else:
                    self.kill_snake(snake)
                    continue
                    
            # Obstacle Collision
            if [head[0], head[1]] in [[o.x, o.y] for o in self.obstacles]:
                if snake.shield_timer > 0:
                    snake.shield_timer = 0
                    # Bounce backwards by popping segment and resetting direction
                    self.audio.play_sound("rotten")
                else:
                    self.kill_snake(snake)
                    continue
                    
            # Self or Other Snake Collision
            # If ghost/shield mode is active, we can pass through tails, but NOT opposing heads.
            has_shield = (snake.shield_timer > 0)
            
            for other_snake in self.snakes:
                # Check segment matches
                for idx, seg in enumerate(other_snake.segments):
                    # Skip head-to-head collision checks here (checked below)
                    if other_snake.snake_id == snake.snake_id and idx == 0:
                        continue
                        
                    if head == seg:
                        # Collision!
                        if has_shield:
                            # Pass through tail safely (Ghost Mode logic)
                            pass
                        else:
                            self.kill_snake(snake)
                            break
                            
            # Head-to-Head Collision
            for other_snake in self.snakes:
                if other_snake.snake_id != snake.snake_id and other_snake.alive:
                    other_head = other_snake.segments[0]
                    if head == other_head:
                        # Both crash!
                        self.kill_snake(snake)
                        self.kill_snake(other_snake)
                        
        # 9. Verify End Conditions
        if self.player_setup == "1 Player" and not self.snakes[0].alive:
            self.trigger_game_over()
        elif self.player_setup == "Player vs AI" and not self.snakes[0].alive:
            self.trigger_game_over()
        elif self.player_setup in ["Co-op", "Versus"]:
            # If all human players are dead
            humans_alive = any(s.alive and s.snake_id in [0, 1] for s in self.snakes)
            if not humans_alive:
                self.trigger_game_over()

    def add_points(self, snake_id, amount):
        if snake_id == 0:
            self.score = max(0, self.score + amount)
        else:
            self.score_p2 = max(0, self.score_p2 + amount)

    def kill_snake(self, snake):
        snake.alive = False
        self.audio.play_sound("crash")
        # Explode all segments into particles
        for seg in snake.segments:
            # Color is corresponding snake theme color
            color = self.themes.snake1_color if snake.snake_id == 0 else (self.themes.snake2_color if snake.snake_id == 1 else self.themes.ai_snake_color)
            self.particles.spawn_burst(seg[0] + self.config.block_size/2, seg[1] + self.config.block_size/2, color, count=10)

    def trigger_game_over(self):
        self.state = "GAME_OVER"
        self.audio.stop_bgm()
        
        # Check if score qualifies for leaderboard
        # In multi-player setups, we check P1 score
        if self.leaderboard.is_high_score(self.game_mode, self.score) and not self.last_score_saved:
            self.input_name = ""
            self.state = "NAME_INPUT"

    def update_menu(self):
        pass # Keyboard navigation handled directly in render if needed, mouse click does selection

    def render(self):
        # Calculate alpha for smooth movement interpolation
        alpha = 0.0
        if self.state == "GAME":
            base_speed = float(self.config.snake_speed)
            has_speed = any(s.speed_boost_timer > 0 for s in self.snakes if s.alive)
            has_slow = any(s.slow_motion_timer > 0 for s in self.snakes if s.alive)
            
            active_speed = base_speed
            if has_speed: active_speed *= 1.5
            elif has_slow: active_speed *= 0.6
            
            logic_interval = 1.0 / active_speed
            alpha = min(1.0, self.logic_accumulator / logic_interval)
            
        self.themes.draw_background(self.screen, self.config.width, self.config.height, self.time_tick)
        
        if self.state == "GAME" or self.state == "PAUSED":
            # 1. Draw Portals
            for portal in self.portals:
                self.themes.draw_portal(self.screen, portal.pos_orange, "orange")
                self.themes.draw_portal(self.screen, portal.pos_blue, "blue")
                
            # 2. Draw Obstacles
            for obs in self.obstacles:
                self.themes.draw_obstacle(self.screen, [obs.x, obs.y])
                
            # 3. Draw Foods
            for food in self.foods:
                self.themes.draw_food(self.screen, [food.x, food.y], food.type, pygame.time.get_ticks())
                
            # 4. Draw Snakes
            for snake in self.snakes:
                if snake.alive:
                    interp_segs = snake.get_interpolated_segments(alpha)
                    for i, pos in enumerate(interp_segs):
                        is_head = (i == 0)
                        # Speed effect scales segment slightly
                        scale = 1.1 if snake.speed_boost_timer > 0 else (0.8 if snake.slow_motion_timer > 0 else 1.0)
                        # Shield effect adds glowing circle
                        if is_head and snake.shield_timer > 0:
                            # Draw cyan halo around head
                            self.themes.draw_glow_circle(self.screen, (100, 255, 255), (pos[0] + self.config.block_size/2, pos[1] + self.config.block_size/2), int(self.config.block_size * 0.9), 10, 15)
                            
                        self.themes.draw_snake_segment(self.screen, pos, is_head, snake.snake_id, snake.direction, scale)
                        
            # 5. Draw Particles
            self.particles.draw(self.screen)
            
            # 6. Draw HUD Overlay
            self.draw_hud()
            
            # Scanlines overlay for Retro Theme
            self.themes.draw_overlay(self.screen, self.config.width, self.config.height)
            
            if self.state == "PAUSED":
                self.draw_paused_overlay()
                
        elif self.state == "MENU":
            self.draw_main_menu()
        elif self.state == "MODE_SELECT":
            self.draw_mode_select()
        elif self.state == "SETUP_SELECT":
            self.draw_setup_select()
        elif self.state == "SETTINGS":
            self.draw_settings_screen()
        elif self.state == "LEADERBOARD":
            self.draw_leaderboard_screen()
        elif self.state == "GAME_OVER":
            self.draw_game_over_screen()
        elif self.state == "NAME_INPUT":
            self.draw_name_input_screen()
            
        pygame.display.flip()

    def draw_hud(self):
        c = self.themes.text_color
        # Draw Score panel top bar
        score_text = f"P1 Score: {self.score}"
        if self.player_setup in ["Co-op", "Versus", "Player vs AI"]:
            score_text += f"   P2 Score: {self.score_p2}"
            
        self.themes.render_text(self.screen, score_text, 22, c, (150, 20))
        
        # Display Active Mode
        self.themes.render_text(self.screen, f"Mode: {self.game_mode}", 20, c, (self.config.width - 120, 20))
        
        # Display Mode Specific HUD
        if self.game_mode == "Time Attack":
            time_c = (255, 60, 60) if self.game_time_left < 10 else c
            self.themes.render_text(self.screen, f"Time: {int(self.game_time_left)}s", 22, time_c, (self.config.width // 2, 20))
            
        elif self.game_mode == "Survival":
            # Draw Hunger Bar
            self.themes.render_text(self.screen, "Hunger:", 18, c, (self.config.width // 2 - 80, 20))
            hb_rect = pygame.Rect(self.config.width // 2 - 40, 12, 100, 14)
            pygame.draw.rect(self.screen, (60, 60, 65), hb_rect)
            
            # Fill bar based on health
            fill_w = int(self.hunger_bar)
            fill_color = (255, 80, 80) if self.hunger_bar < 30 else (100, 255, 100)
            pygame.draw.rect(self.screen, fill_color, [hb_rect.x, hb_rect.y, fill_w, hb_rect.h])
            
        # Draw active power-ups icons under score if any player has them
        pu_y = 45
        for s in self.snakes:
            if s.snake_id == 0 and s.alive:
                lbls = []
                if s.speed_boost_timer > 0: lbls.append(f"SPEED ({s.speed_boost_timer//10}s)")
                if s.slow_motion_timer > 0: lbls.append(f"SLOW ({s.slow_motion_timer//10}s)")
                if s.shield_timer > 0: lbls.append(f"SHIELD ({s.shield_timer//10}s)")
                if s.double_points_timer > 0: lbls.append(f"2x PTS ({s.double_points_timer//10}s)")
                
                if lbls:
                    self.themes.render_text(self.screen, "Power-ups: " + ", ".join(lbls), 16, self.themes.powerup_color, (150, pu_y))

    def draw_button(self, text, rx, ry, rw, rh, bg_normal, bg_hover, text_color):
        mx, my = pygame.mouse.get_pos()
        hover = (rx <= mx <= rx + rw and ry <= my <= ry + rh)
        color = bg_hover if hover else bg_normal
        
        # Rounded rectangles for Dark Mode, Neon Glows for Cyberpunk, Sharp for Retro
        if self.config.theme == "Classic Retro":
            pygame.draw.rect(self.screen, color, [rx, ry, rw, rh])
            pygame.draw.rect(self.screen, text_color, [rx, ry, rw, rh], 2)
        elif self.config.theme == "Cyberpunk":
            self.themes.draw_glow_rect(self.screen, color, [rx, ry, rw, rh], glow_radius=4, alpha=10)
        else: # Dark Mode
            pygame.draw.rect(self.screen, color, [rx, ry, rw, rh], border_radius=6)
            
        self.themes.render_text(self.screen, text, 22, text_color, (rx + rw // 2, ry + rh // 2))

    def draw_main_menu(self):
        c = self.themes.text_color
        # Title
        self.themes.render_text(self.screen, "S N A K E   R E I M A G I N E D", 44, c, (400, 100), bold=True)
        
        btn_normal = (50, 50, 70) if self.config.theme == "Cyberpunk" else ((200, 225, 100) if self.config.theme == "Classic Retro" else (45, 45, 52))
        btn_hover = (100, 0, 200) if self.config.theme == "Cyberpunk" else ((130, 155, 35) if self.config.theme == "Classic Retro" else (65, 65, 75))
        
        self.draw_button("Play Game", 300, 220, 200, 45, btn_normal, btn_hover, c)
        
        # Check if saved file exists to enable load button
        has_save = os.path.exists("save_game.json")
        load_color = c if has_save else (100, 100, 100)
        self.draw_button("Resume Game", 300, 280, 200, 45, btn_normal if has_save else (20, 20, 25), btn_hover if has_save else (20, 20, 25), load_color)
        
        self.draw_button("Leaderboard", 300, 340, 200, 45, btn_normal, btn_hover, c)
        self.draw_button("Settings", 300, 400, 200, 45, btn_normal, btn_hover, c)
        self.draw_button("Quit", 300, 460, 200, 45, btn_normal, btn_hover, c)

    def draw_mode_select(self):
        c = self.themes.text_color
        self.themes.render_text(self.screen, "Select Game Mode", 38, c, (400, 100), bold=True)
        
        btn_normal = (50, 50, 70) if self.config.theme == "Cyberpunk" else ((200, 225, 100) if self.config.theme == "Classic Retro" else (45, 45, 52))
        btn_hover = (100, 0, 200) if self.config.theme == "Cyberpunk" else ((130, 155, 35) if self.config.theme == "Classic Retro" else (65, 65, 75))
        
        self.draw_button("Classic Mode", 300, 200, 200, 45, btn_normal, btn_hover, c)
        self.draw_button("Time Attack", 300, 260, 200, 45, btn_normal, btn_hover, c)
        self.draw_button("Survival Mode", 300, 320, 200, 45, btn_normal, btn_hover, c)
        
        self.draw_button("Back", 300, 400, 200, 45, (80, 40, 40), (140, 60, 60), c)

    def draw_setup_select(self):
        c = self.themes.text_color
        self.themes.render_text(self.screen, f"Select Setup ({self.game_mode})", 38, c, (400, 100), bold=True)
        
        btn_normal = (50, 50, 70) if self.config.theme == "Cyberpunk" else ((200, 225, 100) if self.config.theme == "Classic Retro" else (45, 45, 52))
        btn_hover = (100, 0, 200) if self.config.theme == "Cyberpunk" else ((130, 155, 35) if self.config.theme == "Classic Retro" else (65, 65, 75))
        
        self.draw_button("Single Player", 300, 180, 200, 40, btn_normal, btn_hover, c)
        self.draw_button("Local Co-op", 300, 240, 200, 40, btn_normal, btn_hover, c)
        self.draw_button("Local Versus (Tron)", 300, 300, 200, 40, btn_normal, btn_hover, c)
        self.draw_button("vs AI Opponent", 300, 360, 200, 40, btn_normal, btn_hover, c)
        
        self.draw_button("Back", 300, 440, 200, 40, (80, 40, 40), (140, 60, 60), c)

    def draw_paused_overlay(self):
        # Semi transparent background
        surf = pygame.Surface((self.config.width, self.config.height), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 160))
        self.screen.blit(surf, (0, 0))
        
        c = (255, 255, 255)
        self.themes.render_text(self.screen, "G A M E   P A U S E D", 40, c, (400, 150), bold=True)
        
        btn_normal = (50, 50, 70)
        btn_hover = (100, 0, 200)
        
        self.draw_button("Resume", 300, 220, 200, 45, btn_normal, btn_hover, c)
        self.draw_button("Save & Exit", 300, 280, 200, 45, btn_normal, btn_hover, c)
        self.draw_button("Quit without Save", 300, 340, 200, 45, (100, 30, 30), (160, 40, 40), c)

    def draw_settings_screen(self):
        c = self.themes.text_color
        self.themes.render_text(self.screen, "Settings", 38, c, (400, 80), bold=True)
        
        # Sound Toggle row
        self.themes.render_text(self.screen, "Audio Enabled:", 22, c, (320, 215))
        sound_txt = "ON" if self.config.sound_enabled else "OFF"
        sound_color = (0, 255, 100) if self.config.sound_enabled else (255, 100, 100)
        self.draw_button(sound_txt, 480, 200, 60, 30, (50, 50, 50), (80, 80, 80), sound_color)
        
        # Theme Row
        self.themes.render_text(self.screen, "Active Theme:", 22, c, (320, 265))
        self.draw_button(self.config.theme, 450, 250, 130, 30, (50, 50, 50), (80, 80, 80), c)
        
        # Volume Sliders
        # BGM Volume
        self.themes.render_text(self.screen, f"Music: {int(self.config.bgm_volume*100)}%", 22, c, (250, 320))
        pygame.draw.rect(self.screen, (70, 70, 75), [350, 317, 200, 6])
        pygame.draw.circle(self.screen, (0, 255, 255), (350 + int(self.config.bgm_volume * 200), 320), 8)
        
        # SFX Volume
        self.themes.render_text(self.screen, f"SFX: {int(self.config.sfx_volume*100)}%", 22, c, (250, 370))
        pygame.draw.rect(self.screen, (70, 70, 75), [350, 367, 200, 6])
        pygame.draw.circle(self.screen, (0, 255, 255), (350 + int(self.config.sfx_volume * 200), 370), 8)
        
        # Controls display hint
        p1_ctrl = "P1: ARROW KEYS"
        p2_ctrl = "P2: WASD KEYS"
        self.themes.render_text(self.screen, p1_ctrl, 18, (150, 150, 150), (400, 408))
        self.themes.render_text(self.screen, p2_ctrl, 18, (150, 150, 150), (400, 425))
        
        self.draw_button("Back", 300, 450, 200, 40, (80, 40, 40), (140, 60, 60), c)

    def draw_leaderboard_screen(self):
        c = self.themes.text_color
        self.themes.render_text(self.screen, "High Scores Leaderboard", 38, c, (400, 80), bold=True)
        
        # Mode selector Tabs
        btn_normal = (50, 50, 55)
        btn_active = (100, 100, 200) if self.config.theme == "Cyberpunk" else ((25, 45, 10) if self.config.theme == "Classic Retro" else (80, 80, 90))
        
        self.draw_button("Classic", 150, 150, 130, 35, btn_active if self.active_leaderboard_mode == "Classic" else btn_normal, btn_active, c)
        self.draw_button("Time Attack", 300, 150, 130, 35, btn_active if self.active_leaderboard_mode == "Time Attack" else btn_normal, btn_active, c)
        self.draw_button("Survival", 450, 150, 130, 35, btn_active if self.active_leaderboard_mode == "Survival" else btn_normal, btn_active, c)
        
        # Render high score rows
        scores = self.leaderboard.get_scores(self.active_leaderboard_mode)
        
        start_y = 210
        if not scores:
            self.themes.render_text(self.screen, "No scores recorded yet", 22, (150, 150, 150), (400, start_y + 80))
        else:
            for idx, entry in enumerate(scores):
                # Formulate row text
                pos_txt = f"{idx + 1}."
                name_txt = entry["name"]
                score_txt = str(entry["score"])
                date_txt = entry["date"]
                
                row_y = start_y + idx * 24
                
                # Left aligned positioning
                self.themes.render_text(self.screen, pos_txt, 20, c, (200, row_y))
                self.themes.render_text(self.screen, name_txt, 20, c, (280, row_y))
                self.themes.render_text(self.screen, score_txt, 20, c, (450, row_y))
                self.themes.render_text(self.screen, date_txt, 20, (150, 150, 150), (580, row_y))
                
        self.draw_button("Back to Menu", 300, 480, 200, 40, (80, 40, 40), (140, 60, 60), c)

    def draw_game_over_screen(self):
        c = self.themes.text_color
        self.themes.render_text(self.screen, "G A M E   O V E R", 44, (255, 50, 50), (400, 130), bold=True)
        
        score_info = f"Final Score: {self.score}"
        if self.player_setup in ["Co-op", "Versus"]:
            score_info = f"P1: {self.score}   P2: {self.score_p2}"
        self.themes.render_text(self.screen, score_info, 28, c, (400, 200))
        
        self.themes.render_text(self.screen, f"Mode Played: {self.game_mode} ({self.player_setup})", 20, (150, 150, 150), (400, 240))
        
        btn_normal = (50, 50, 70) if self.config.theme == "Cyberpunk" else ((200, 225, 100) if self.config.theme == "Classic Retro" else (45, 45, 52))
        btn_hover = (100, 0, 200) if self.config.theme == "Cyberpunk" else ((130, 155, 35) if self.config.theme == "Classic Retro" else (65, 65, 75))
        
        self.draw_button("Play Again", 300, 380, 200, 45, btn_normal, btn_hover, c)
        self.draw_button("Exit to Menu", 300, 440, 200, 45, (80, 40, 40), (140, 60, 60), c)

    def draw_name_input_screen(self):
        c = self.themes.text_color
        self.themes.render_text(self.screen, "NEW HIGH SCORE!", 38, (0, 255, 150), (400, 120), bold=True)
        self.themes.render_text(self.screen, f"Your Score: {self.score}", 26, c, (400, 180))
        self.themes.render_text(self.screen, "Enter your name:", 22, c, (400, 240))
        
        # Display Box for typing
        box_rect = pygame.Rect(250, 280, 300, 50)
        pygame.draw.rect(self.screen, (40, 40, 48), box_rect, border_radius=4)
        pygame.draw.rect(self.screen, (0, 255, 240) if self.config.theme == "Cyberpunk" else (100, 100, 100), box_rect, 2, border_radius=4)
        
        # Cursor blink
        cursor = "_" if (pygame.time.get_ticks() // 500) % 2 == 0 else ""
        self.themes.render_text(self.screen, self.input_name + cursor, 28, (255, 255, 255), (400, 305))
        
        self.themes.render_text(self.screen, "Press ENTER to save", 18, (150, 150, 150), (400, 360))
