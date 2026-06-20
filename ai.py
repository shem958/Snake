from game_objects import Snake
from collections import deque
import random

class AISnake(Snake):
    def __init__(self, start_pos, start_dir, snake_id, block_size):
        super().__init__(start_pos, start_dir, snake_id, block_size)
        self.target_food = None

    def decide_move(self, foods, obstacles, all_snakes_segments, width, height, wrap_around=False):
        if not self.alive:
            return
            
        bs = self.block_size
        head = self.segments[0]
        
        # 1. Identify target foods (ignore rotten food)
        targets = []
        for food in foods:
            if food.type != "rotten":
                targets.append([food.x, food.y])
                
        if not targets:
            # Fallback to any food if only rotten is left, or just wait
            targets = [[f.x, f.y] for f in foods]
            
        # 2. Run BFS to find path to closest food
        path = self.bfs_find_path(head, targets, obstacles, all_snakes_segments, width, height, wrap_around)
        
        if path:
            self.turn(path[0])
            return
            
        # 3. Fallback: BFS failed (no path to food). Find safest adjacent cell.
        best_dir = self.find_fallback_move(head, obstacles, all_snakes_segments, width, height, wrap_around)
        if best_dir:
            self.turn(best_dir)

    def is_cell_safe(self, cell, obstacles, all_snakes_segments, width, height, wrap_around):
        x, y = cell
        
        # Handle wrap around
        if wrap_around:
            x %= width
            y %= height
        else:
            if x < 0 or x >= width or y < 0 or y >= height:
                return False
                
        # Check obstacles
        if [x, y] in obstacles:
            return False
            
        # Check snake tails (including itself)
        # Note: all_snakes_segments contains all segments of all snakes
        if [x, y] in all_snakes_segments:
            return False
            
        return True

    def bfs_find_path(self, start, targets, obstacles, all_snakes_segments, width, height, wrap_around):
        bs = self.block_size
        queue = deque([(start, [])])
        visited = {tuple(start)}
        
        # Keep search limit to prevent lag
        max_search = 300
        searched = 0
        
        target_set = {tuple(t) for t in targets}
        
        directions = {
            "up": (0, -bs),
            "down": (0, bs),
            "left": (-bs, 0),
            "right": (bs, 0)
        }
        
        while queue and searched < max_search:
            curr, path = queue.popleft()
            searched += 1
            
            curr_tup = tuple(curr)
            if curr_tup in target_set:
                return path
                
            for direction, (dx, dy) in directions.items():
                next_cell = [curr[0] + dx, curr[1] + dy]
                if wrap_around:
                    next_cell[0] %= width
                    next_cell[1] %= height
                    
                next_tup = tuple(next_cell)
                if next_tup not in visited:
                    if self.is_cell_safe(next_cell, obstacles, all_snakes_segments, width, height, wrap_around):
                        visited.add(next_tup)
                        queue.append((next_cell, path + [direction]))
                        
        return None

    def find_fallback_move(self, head, obstacles, all_snakes_segments, width, height, wrap_around):
        bs = self.block_size
        directions = {
            "up": (0, -bs),
            "down": (0, bs),
            "left": (-bs, 0),
            "right": (bs, 0)
        }
        
        # Gather all safe immediate moves
        safe_moves = []
        for direction, (dx, dy) in directions.items():
            cell = [head[0] + dx, head[1] + dy]
            if wrap_around:
                cell[0] %= width
                cell[1] %= height
                
            # Avoid going backwards immediately
            opposites = {"up": "down", "down": "up", "left": "right", "right": "left"}
            if direction == opposites.get(self.direction):
                continue
                
            if self.is_cell_safe(cell, obstacles, all_snakes_segments, width, height, wrap_around):
                safe_moves.append((direction, cell))
                
        if not safe_moves:
            return None # No safe moves at all
            
        # For each safe move, do a quick DFS/BFS lookahead to see how many safe steps are reachable.
        # This prevents the AI from steering into a 1-block dead end.
        best_dir = None
        max_reachable = -1
        
        for direction, cell in safe_moves:
            reachable_count = self.count_reachable_space(cell, obstacles, all_snakes_segments, width, height, wrap_around, max_depth=15)
            if reachable_count > max_reachable:
                max_reachable = reachable_count
                best_dir = direction
                
        return best_dir

    def count_reachable_space(self, start, obstacles, all_snakes_segments, width, height, wrap_around, max_depth=15):
        # Counts how many open cells can be reached from a starting point up to a maximum depth
        bs = self.block_size
        queue = deque([(start, 0)])
        visited = {tuple(start)}
        count = 0
        
        directions = [(0, -bs), (0, bs), (-bs, 0), (bs, 0)]
        
        while queue:
            curr, depth = queue.popleft()
            if depth >= max_depth:
                continue
                
            count += 1
            
            for dx, dy in directions:
                next_cell = [curr[0] + dx, curr[1] + dy]
                if wrap_around:
                    next_cell[0] %= width
                    next_cell[1] %= height
                    
                next_tup = tuple(next_cell)
                if next_tup not in visited:
                    if self.is_cell_safe(next_cell, obstacles, all_snakes_segments, width, height, wrap_around):
                        visited.add(next_tup)
                        queue.append((next_cell, depth + 1))
                        
        return count
