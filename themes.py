import pygame
import math
import random

class ThemeEngine:
    def __init__(self, config):
        self.config = config
        self.set_theme(config.theme)
        
    def set_theme(self, theme_name):
        self.theme_name = theme_name
        
        # Color Palettes
        if theme_name == "Classic Retro":
            self.bg_color = (140, 165, 40)
            self.grid_color = (130, 155, 35)
            self.snake1_color = (25, 45, 10)
            self.snake2_color = (50, 70, 20)
            self.ai_snake_color = (60, 80, 25)
            self.food_std_color = (25, 45, 10)
            self.food_rot_color = (15, 20, 10)
            self.food_prey_color = (25, 45, 10)
            self.powerup_color = (25, 45, 10)
            self.obstacle_color = (25, 45, 10)
            self.text_color = (15, 20, 10)
            
        elif theme_name == "Cyberpunk":
            self.bg_color = (10, 8, 20)
            self.grid_color = (20, 15, 40)
            self.snake1_color = (0, 255, 240)      # Neon Cyan
            self.snake2_color = (255, 0, 180)      # Neon Magenta
            self.ai_snake_color = (255, 215, 0)    # Neon Gold
            self.food_std_color = (255, 30, 60)     # Neon Red
            self.food_rot_color = (50, 150, 50)     # Neon Green / Toxic
            self.food_prey_color = (150, 80, 255)   # Purple prey
            self.powerup_color = (0, 255, 100)     # Neon Light Green
            self.obstacle_color = (100, 100, 120)
            self.text_color = (255, 255, 255)
            
        else:  # Dark Mode (Default)
            self.bg_color = (30, 30, 35)
            self.grid_color = (38, 38, 45)
            self.snake1_color = (130, 220, 180)     # Pastel Mint
            self.snake2_color = (180, 160, 230)     # Pastel Lavender
            self.ai_snake_color = (240, 170, 140)   # Pastel Salmon
            self.food_std_color = (230, 120, 120)   # Pastel Coral
            self.food_rot_color = (100, 115, 100)   # Dull Greenish
            self.food_prey_color = (140, 180, 210)  # Light Blue
            self.powerup_color = (235, 200, 100)    # Pastel Yellow
            self.obstacle_color = (60, 60, 65)
            self.text_color = (220, 220, 225)

    def draw_background(self, display, width, height, time_tick):
        display.fill(self.bg_color)
        
        # Draw grid lines for Cyberpunk and Dark Mode
        if self.theme_name in ["Cyberpunk", "Dark Mode"]:
            bs = self.config.block_size
            for x in range(0, width, bs):
                pygame.draw.line(display, self.grid_color, (x, 0), (x, height))
            for y in range(0, height, bs):
                pygame.draw.line(display, self.grid_color, (0, y), (width, y))
                
        # Cyberpunk ambient grids/background glow
        if self.theme_name == "Cyberpunk":
            # Add a slow moving subtle grid effect or grid dots
            pass

    def draw_glow_circle(self, display, color, center, radius, glow_radius=15, alpha=8):
        # Draw multiple semi-transparent circles to create a glow
        x, y = int(center[0]), int(center[1])
        for r in range(radius + glow_radius, radius, -2):
            surface = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(surface, color + (alpha,), (r, r), r)
            display.blit(surface, (x - r, y - r))
        pygame.draw.circle(display, color, (x, y), radius)

    def draw_glow_rect(self, display, color, rect, glow_radius=10, alpha=8):
        x, y, w, h = rect
        for g in range(glow_radius, 0, -2):
            g_rect = pygame.Rect(x - g, y - g, w + 2*g, h + 2*g)
            surface = pygame.Surface((g_rect.w, g_rect.h), pygame.SRCALPHA)
            pygame.draw.rect(surface, color + (alpha,), (0, 0, g_rect.w, g_rect.h), border_radius=4)
            display.blit(surface, (g_rect.x, g_rect.y))
        pygame.draw.rect(display, color, (x, y, w, h), border_radius=4)

    def draw_snake_segment(self, display, pos, is_head, snake_id, direction="right", scale=1.0):
        bs = self.config.block_size
        center_x = pos[0] + bs / 2
        center_y = pos[1] + bs / 2
        radius = int((bs / 2) * scale * 0.9)
        
        # Select color based on snake_id
        if snake_id == 0:
            color = self.snake1_color
        elif snake_id == 1:
            color = self.snake2_color
        else:
            color = self.ai_snake_color
            
        if self.theme_name == "Classic Retro":
            # Sharp square blocks
            r_val = pygame.Rect(int(pos[0] + bs*0.05), int(pos[1] + bs*0.05), int(bs*0.9), int(bs*0.9))
            pygame.draw.rect(display, color, r_val)
            # Eyes for head
            if is_head:
                eye_color = self.bg_color
                pygame.draw.rect(display, eye_color, [int(pos[0] + bs*0.2), int(pos[1] + bs*0.2), int(bs*0.2), int(bs*0.2)])
                pygame.draw.rect(display, eye_color, [int(pos[0] + bs*0.6), int(pos[1] + bs*0.2), int(bs*0.2), int(bs*0.2)])
                
        elif self.theme_name == "Cyberpunk":
            # Glowing rounded circles or capsules
            self.draw_glow_circle(display, color, (center_x, center_y), radius, glow_radius=8, alpha=12)
            if is_head:
                # Add neon eyes
                eye_color = (255, 255, 255)
                # Offset eyes based on direction
                dx, dy = 0, 0
                if direction == "up": dx, dy = int(bs*0.2), int(-bs*0.15)
                elif direction == "down": dx, dy = int(bs*0.2), int(bs*0.15)
                elif direction == "left": dx, dy = int(-bs*0.15), int(bs*0.2)
                elif direction == "right": dx, dy = int(bs*0.15), int(bs*0.2)
                
                if direction in ["up", "down"]:
                    pygame.draw.circle(display, eye_color, (int(center_x - dx), int(center_y + dy)), 2)
                    pygame.draw.circle(display, eye_color, (int(center_x + dx), int(center_y + dy)), 2)
                else:
                    pygame.draw.circle(display, eye_color, (int(center_x + dx), int(center_y - dy)), 2)
                    pygame.draw.circle(display, eye_color, (int(center_x + dx), int(center_y + dy)), 2)
                    
        else:  # Dark Mode (Sleek Minimalist)
            # Smooth rounded segment
            pygame.draw.circle(display, color, (int(center_x), int(center_y)), radius)
            if is_head:
                eye_color = (40, 40, 40)
                dx, dy = 0, 0
                if direction == "up": dx, dy = int(bs*0.2), int(-bs*0.1)
                elif direction == "down": dx, dy = int(bs*0.2), int(bs*0.1)
                elif direction == "left": dx, dy = int(-bs*0.1), int(bs*0.2)
                elif direction == "right": dx, dy = int(bs*0.1), int(bs*0.2)
                
                if direction in ["up", "down"]:
                    pygame.draw.circle(display, eye_color, (int(center_x - dx), int(center_y + dy)), 3)
                    pygame.draw.circle(display, eye_color, (int(center_x + dx), int(center_y + dy)), 3)
                else:
                    pygame.draw.circle(display, eye_color, (int(center_x + dx), int(center_y - dy)), 3)
                    pygame.draw.circle(display, eye_color, (int(center_x + dx), int(center_y + dy)), 3)

    def draw_food(self, display, pos, food_type, anim_timer):
        bs = self.config.block_size
        center_x = int(pos[0] + bs / 2)
        center_y = int(pos[1] + bs / 2)
        
        # Add a subtle scaling pulse based on anim_timer
        pulse = 1.0 + 0.1 * math.sin(anim_timer * 0.1)
        radius = int((bs / 2) * 0.85 * pulse)
        
        if food_type == "standard":
            color = self.food_std_color
        elif food_type == "rotten":
            color = self.food_rot_color
        elif food_type == "prey":
            color = self.food_prey_color
        else:  # PowerUp
            color = self.powerup_color
            
        if self.theme_name == "Classic Retro":
            # Square food, no animation
            size = int(bs * 0.7)
            pygame.draw.rect(display, color, [int(center_x - size/2), int(center_y - size/2), size, size])
            
        elif self.theme_name == "Cyberpunk":
            if food_type == "standard":
                self.draw_glow_circle(display, color, (center_x, center_y), radius, glow_radius=12, alpha=15)
            elif food_type == "rotten":
                # Spiky or pulsing toxic bubble
                self.draw_glow_circle(display, color, (center_x, center_y), radius - 2, glow_radius=6, alpha=10)
                # Outer dots
                for angle in [0, 90, 180, 270]:
                    dx = int((radius + 2) * math.cos(math.radians(angle + anim_timer * 2)))
                    dy = int((radius + 2) * math.sin(math.radians(angle + anim_timer * 2)))
                    pygame.draw.circle(display, (100, 255, 100), (center_x + dx, center_y + dy), 2)
            elif food_type == "prey":
                # Draw a neon diamond with a mouse tail
                points = [
                    (center_x, center_y - radius),
                    (center_x + radius, center_y),
                    (center_x, center_y + radius),
                    (center_x - radius, center_y)
                ]
                pygame.draw.polygon(display, color, points)
                # Tail
                tail_len = int(radius * 1.2)
                tail_end_x = center_x - int(tail_len * math.cos(anim_timer * 0.1))
                tail_end_y = center_y + radius
                pygame.draw.line(display, color, (center_x, center_y + int(radius/2)), (tail_end_x, tail_end_y), 2)
            else:  # Power-up (Double points, shield, speed, slow)
                # Golden star or glowing shield shape
                self.draw_glow_circle(display, color, (center_x, center_y), radius, glow_radius=15, alpha=20)
                # Text overlay for type
                font = pygame.font.SysFont(None, 18)
                p_text = "?"
                if "speed" in food_type: p_text = "S"
                elif "slow" in food_type: p_text = "T"
                elif "shield" in food_type: p_text = "G"
                elif "double" in food_type: p_text = "2X"
                
                txt = font.render(p_text, True, (0, 0, 0))
                display.blit(txt, txt.get_rect(center=(center_x, center_y)))
                
        else:  # Dark Mode (Sleek)
            if food_type == "standard":
                pygame.draw.circle(display, color, (center_x, center_y), radius)
                # Little leaf
                pygame.draw.circle(display, (100, 180, 100), (center_x + 3, center_y - radius), 3)
            elif food_type == "rotten":
                # Dark core
                pygame.draw.circle(display, color, (center_x, center_y), radius)
                pygame.draw.circle(display, (50, 50, 50), (center_x, center_y), int(radius * 0.5))
            elif food_type == "prey":
                # Smooth round mouse body
                pygame.draw.circle(display, color, (center_x, center_y), radius)
                # Ears
                pygame.draw.circle(display, color, (center_x - int(radius*0.6), center_y - int(radius*0.6)), int(radius*0.4))
                pygame.draw.circle(display, color, (center_x + int(radius*0.6), center_y - int(radius*0.6)), int(radius*0.4))
            else:
                pygame.draw.circle(display, color, (center_x, center_y), radius)
                # Inscribe icon or character
                font = pygame.font.SysFont(None, 16)
                p_char = "$"
                if "speed" in food_type: p_char = ">>"
                elif "slow" in food_type: p_char = "<<"
                elif "shield" in food_type: p_char = "O"
                elif "double" in food_type: p_char = "x2"
                txt = font.render(p_char, True, (30, 30, 35))
                display.blit(txt, txt.get_rect(center=(center_x, center_y)))

    def draw_portal(self, display, pos, color_type):
        bs = self.config.block_size
        center_x = int(pos[0] + bs / 2)
        center_y = int(pos[1] + bs / 2)
        radius = int(bs / 2 * 0.95)
        
        color = (255, 140, 0) if color_type == "orange" else (0, 191, 255)
        
        if self.theme_name == "Classic Retro":
            # Simple border
            pygame.draw.rect(display, color, [pos[0], pos[1], bs, bs], 2)
            pygame.draw.rect(display, color, [pos[0]+4, pos[1]+4, bs-8, bs-8], 1)
        elif self.theme_name == "Cyberpunk":
            # Swirling vortex glow
            self.draw_glow_circle(display, color, (center_x, center_y), radius - 2, glow_radius=10, alpha=15)
            pygame.draw.circle(display, (255, 255, 255), (center_x, center_y), radius - 5, 2)
        else:  # Dark Mode
            # Sleek double rings
            pygame.draw.circle(display, color, (center_x, center_y), radius, 2)
            pygame.draw.circle(display, color, (center_x, center_y), radius - 4, 1)

    def draw_obstacle(self, display, pos):
        bs = self.config.block_size
        color = self.obstacle_color
        
        if self.theme_name == "Classic Retro":
            pygame.draw.rect(display, color, [pos[0], pos[1], bs, bs])
            pygame.draw.rect(display, self.bg_color, [pos[0]+2, pos[1]+2, bs-4, bs-4], 1)
        elif self.theme_name == "Cyberpunk":
            # Glowing wall block
            self.draw_glow_rect(display, color, [pos[0], pos[1], bs, bs], glow_radius=5, alpha=10)
            pygame.draw.rect(display, (255, 255, 255), [pos[0]+2, pos[1]+2, bs-4, bs-4], 1)
        else:  # Dark Mode
            # Solid block with rounded corners
            pygame.draw.rect(display, color, [pos[0]+1, pos[1]+1, bs-2, bs-2], border_radius=3)

    def draw_overlay(self, display, width, height):
        if self.theme_name == "Classic Retro":
            # Draw green scanlines across the display
            for y in range(0, height, 4):
                scanline = pygame.Surface((width, 1), pygame.SRCALPHA)
                scanline.fill((25, 45, 10, 25))  # Very thin alpha dark green
                display.blit(scanline, (0, y))
                
            # Slightly vignette or screen border shadow
            border = pygame.Surface((width, height), pygame.SRCALPHA)
            pygame.draw.rect(border, (25, 45, 10, 40), (0, 0, width, height), 10)
            display.blit(border, (0, 0))

    def render_text(self, display, text, size, color, center_pos, font_name=None, bold=False):
        font = pygame.font.SysFont(font_name, size, bold=bold)
        
        # If Cyberpunk and text is white/cyan/pink, add a soft text shadow/glow
        if self.theme_name == "Cyberpunk" and color != (0, 0, 0):
            # Glow shadow
            shadow_surf = font.render(text, True, (color[0], color[1], color[2]))
            shadow_surf.set_alpha(100)
            for dx, dy in [(-1,-1), (1,-1), (-1,1), (1,1), (0,-2), (0,2), (-2,0), (2,0)]:
                display.blit(shadow_surf, shadow_surf.get_rect(center=(center_pos[0] + dx, center_pos[1] + dy)))
                
        text_surf = font.render(text, True, color)
        display.blit(text_surf, text_surf.get_rect(center=center_pos))
