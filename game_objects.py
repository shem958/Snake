import random
import pygame
import math

class Snake:
    def __init__(self, start_pos, start_dir, snake_id, block_size):
        self.snake_id = snake_id
        self.block_size = block_size
        self.segments = [list(start_pos)]
        self.prev_segments = [list(start_pos)]
        
        self.direction = start_dir
        self.next_direction_queue = []
        
        self.growth_left = 0
        self.alive = True
        
        # Power-ups timers in game ticks
        self.speed_boost_timer = 0
        self.slow_motion_timer = 0
        self.shield_timer = 0
        self.double_points_timer = 0

    def turn(self, new_dir):
        # Prevent immediately moving backward
        opposites = {
            "up": "down",
            "down": "up",
            "left": "right",
            "right": "left"
        }
        
        current_dir = self.direction
        if self.next_direction_queue:
            current_dir = self.next_direction_queue[-1]
            
        if new_dir != opposites.get(current_dir):
            # Limit queue size to 2 to avoid buffering too many inputs
            if len(self.next_direction_queue) < 2:
                self.next_direction_queue.append(new_dir)

    def update_timers(self):
        if self.speed_boost_timer > 0: self.speed_boost_timer -= 1
        if self.slow_motion_timer > 0: self.slow_motion_timer -= 1
        if self.shield_timer > 0: self.shield_timer -= 1
        if self.double_points_timer > 0: self.double_points_timer -= 1

    def move(self, width, height, wrap_around=False):
        if not self.alive:
            return
            
        # Dequeue next direction if available
        if self.next_direction_queue:
            self.direction = self.next_direction_queue.pop(0)
            
        self.update_timers()
        
        # Cache current segments as previous segments for interpolation
        self.prev_segments = [list(seg) for seg in self.segments]
        
        # Calculate new head position
        head = list(self.segments[0])
        bs = self.block_size
        
        if self.direction == "up":
            head[1] -= bs
        elif self.direction == "down":
            head[1] += bs
        elif self.direction == "left":
            head[0] -= bs
        elif self.direction == "right":
            head[0] += bs
            
        # Wrap around grid if enabled
        if wrap_around:
            head[0] %= width
            head[1] %= height
            
        # Insert new head
        self.segments.insert(0, head)
        
        # Grow or shrink
        if self.growth_left > 0:
            self.growth_left -= 1
        else:
            # Only remove tail if we are not growing
            self.segments.pop()

    def shrink(self):
        # Shrink snake tail by 1 segment, maintaining at least size 1
        if len(self.segments) > 1:
            self.segments.pop()
            # If prev_segments matches segment count, pop from it too to avoid visual jumps
            if len(self.prev_segments) > len(self.segments):
                self.prev_segments.pop()

    def add_growth(self, amount):
        self.growth_left += amount

    def get_interpolated_segments(self, alpha):
        # Safely interpolate segment drawing positions between ticks
        interpolated = []
        
        # If segments and prev_segments sizes differ, just return current segments
        # (this happens right after growth or shrink triggers)
        if len(self.segments) != len(self.prev_segments):
            return self.segments
            
        bs = self.block_size
        for i in range(len(self.segments)):
            curr = self.segments[i]
            prev = self.prev_segments[i]
            
            # If wrap around or portal teleport occurred, don't interpolate
            if abs(curr[0] - prev[0]) > bs * 1.5 or abs(curr[1] - prev[1]) > bs * 1.5:
                interpolated.append(curr)
            else:
                interp_x = prev[0] + alpha * (curr[0] - prev[0])
                interp_y = prev[1] + alpha * (curr[1] - prev[1])
                interpolated.append([interp_x, interp_y])
                
        return interpolated


class Food:
    def __init__(self, x, y, food_type="standard"):
        self.x = x
        self.y = y
        self.type = food_type  # "standard", "rotten", "prey", "powerup_speed", "powerup_slow", "powerup_shield", "powerup_double"
        
        # Decay timer for powerups to disappear
        self.life_timer = 0
        if "powerup" in food_type or food_type == "rotten":
            self.life_timer = 150  # 150 ticks (~10-15 seconds)

    def update(self):
        if self.life_timer > 0:
            self.life_timer -= 1
            if self.life_timer <= 0:
                return False  # Dead
        return True


class MovingPrey(Food):
    def __init__(self, x, y, block_size):
        super().__init__(x, y, "prey")
        self.block_size = block_size
        self.move_cooldown = 0

    def update_movement(self, snake_heads, obstacles, width, height):
        # Cooldown before moving (moves slower than snakes)
        if self.move_cooldown > 0:
            self.move_cooldown -= 1
            return
            
        self.move_cooldown = 4 # Moves every 4 ticks
        
        # Find closest snake head
        closest_head = None
        min_dist = float('inf')
        for head in snake_heads:
            dist = math.hypot(self.x - head[0], self.y - head[1])
            if dist < min_dist:
                min_dist = dist
                closest_head = head
                
        # Run away if snake head is within 6 blocks
        if closest_head and min_dist < self.block_size * 8:
            # Possible direction offsets
            directions = [
                (0, -self.block_size), # Up
                (0, self.block_size),  # Down
                (-self.block_size, 0), # Left
                (self.block_size, 0)   # Right
            ]
            
            # Rate directions by distance from snake head (prefer further away)
            best_dir = None
            max_dist_after_move = -1
            
            # Shuffle to add organic movement variety
            random.shuffle(directions)
            
            for dx, dy in directions:
                new_x = self.x + dx
                new_y = self.y + dy
                
                # Check bounds
                if new_x < 0 or new_x >= width or new_y < 0 or new_y >= height:
                    continue
                    
                # Check obstacles
                if [new_x, new_y] in obstacles:
                    continue
                    
                dist_after_move = math.hypot(new_x - closest_head[0], new_y - closest_head[1])
                if dist_after_move > max_dist_after_move:
                    max_dist_after_move = dist_after_move
                    best_dir = (dx, dy)
                    
            if best_dir:
                self.x += best_dir[0]
                self.y += best_dir[1]


class Portal:
    def __init__(self, x1, y1, x2, y2):
        self.pos_orange = [x1, y1]
        self.pos_blue = [x2, y2]
        
    def check_teleport(self, snake):
        head = snake.segments[0]
        # Orange portal
        if head == self.pos_orange:
            # Teleport to Blue portal
            # Calculate offset to place outside the portal in direction of travel
            snake.segments[0] = list(self.pos_blue)
            return True
        # Blue portal
        elif head == self.pos_blue:
            # Teleport to Orange portal
            snake.segments[0] = list(self.pos_orange)
            return True
        return False


class Obstacle:
    def __init__(self, x, y, is_moving=False, path=None, speed=1):
        self.x = x
        self.y = y
        self.is_moving = is_moving
        self.path = path  # List of coordinates: [[x1, y1], [x2, y2]]
        self.path_index = 0
        self.speed = speed
        self.move_timer = 0
        self.direction = 1 # 1 for forward, -1 for backward

    def update(self, block_size):
        if not self.is_moving or not self.path:
            return
            
        self.move_timer += 1
        if self.move_timer >= 6: # Move speed
            self.move_timer = 0
            
            # Move towards the next path point
            target = self.path[self.path_index]
            
            dx = target[0] - self.x
            dy = target[1] - self.y
            
            if dx != 0:
                self.x += int(math.copysign(block_size, dx))
            elif dy != 0:
                self.y += int(math.copysign(block_size, dy))
                
            # If reached target, advance index
            if self.x == target[0] and self.y == target[1]:
                self.path_index += self.direction
                if self.path_index >= len(self.path) or self.path_index < 0:
                    self.direction *= -1
                    self.path_index += self.direction * 2
                    self.path_index = max(0, min(self.path_index, len(self.path) - 1))


class Particle:
    def __init__(self, x, y, vx, vy, color, max_life=30):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.life = max_life
        self.max_life = max_life

    def update(self):
        self.x += self.vx
        self.y += self.vy
        # Slow down slightly (friction)
        self.vx *= 0.95
        self.vy *= 0.95
        # Gravity
        self.vy += 0.1
        self.life -= 1
        return self.life > 0

    def draw(self, display):
        alpha = int((self.life / self.max_life) * 255)
        # Create small surface for transparent drawing
        radius = max(1, int((self.life / self.max_life) * 5))
        surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(surface, self.color + (alpha,), (radius, radius), radius)
        display.blit(surface, (int(self.x - radius), int(self.y - radius)))


class ParticleSystem:
    def __init__(self):
        self.particles = []

    def spawn_burst(self, x, y, color, count=15):
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(1.0, 5.0)
            vx = speed * math.cos(angle)
            vy = speed * math.sin(angle) - 1.5  # Upward push bias
            self.particles.append(Particle(x, y, vx, vy, color, random.randint(15, 30)))

    def update(self):
        # Update and filter out dead particles
        self.particles = [p for p in self.particles if p.update()]

    def draw(self, display):
        for p in self.particles:
            p.draw(display)
