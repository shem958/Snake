import json
import os
import pygame

class Config:
    DEFAULT_FILE = "config.json"
    
    def __init__(self):
        self.width = 800
        self.height = 600
        self.block_size = 20
        self.snake_speed = 10  # Grid ticks per second (base)
        self.sound_enabled = True
        self.bgm_volume = 0.3
        self.sfx_volume = 0.5
        self.theme = "Cyberpunk"  # Options: "Classic Retro", "Cyberpunk", "Dark Mode"
        
        # Default Keybindings (pygame key constants)
        self.p1_keys = {
            "up": pygame.K_UP,
            "down": pygame.K_DOWN,
            "left": pygame.K_LEFT,
            "right": pygame.K_RIGHT
        }
        
        self.p2_keys = {
            "up": pygame.K_w,
            "down": pygame.K_s,
            "left": pygame.K_a,
            "right": pygame.K_d
        }
        
        self.load()

    def load(self):
        if os.path.exists(self.DEFAULT_FILE):
            try:
                with open(self.DEFAULT_FILE, "r") as f:
                    data = json.load(f)
                    self.width = data.get("width", self.width)
                    self.height = data.get("height", self.height)
                    self.block_size = data.get("block_size", self.block_size)
                    self.snake_speed = data.get("snake_speed", self.snake_speed)
                    self.sound_enabled = data.get("sound_enabled", self.sound_enabled)
                    self.bgm_volume = data.get("bgm_volume", self.bgm_volume)
                    self.sfx_volume = data.get("sfx_volume", self.sfx_volume)
                    self.theme = data.get("theme", self.theme)
                    
                    if "p1_keys" in data:
                        self.p1_keys.update(data["p1_keys"])
                    if "p2_keys" in data:
                        self.p2_keys.update(data["p2_keys"])
            except Exception as e:
                print(f"Error loading config.json: {e}. Using defaults.")
        else:
            self.save()

    def save(self):
        data = {
            "width": self.width,
            "height": self.height,
            "block_size": self.block_size,
            "snake_speed": self.snake_speed,
            "sound_enabled": self.sound_enabled,
            "bgm_volume": self.bgm_volume,
            "sfx_volume": self.sfx_volume,
            "theme": self.theme,
            "p1_keys": self.p1_keys,
            "p2_keys": self.p2_keys
        }
        try:
            with open(self.DEFAULT_FILE, "w") as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            print(f"Error saving config.json: {e}")
