import json
import os
from datetime import datetime

class Leaderboard:
    DEFAULT_FILE = "leaderboard.json"
    
    def __init__(self):
        self.scores = {
            "Classic": [],
            "Time Attack": [],
            "Survival": []
        }
        self.load_scores()

    def load_scores(self):
        if os.path.exists(self.DEFAULT_FILE):
            try:
                with open(self.DEFAULT_FILE, "r") as f:
                    data = json.load(f)
                    # Merge with existing structure to maintain safety
                    for mode in self.scores:
                        if mode in data:
                            self.scores[mode] = data[mode]
            except Exception as e:
                print(f"Error loading leaderboard.json: {e}")
        else:
            self.save_scores()

    def save_scores(self):
        try:
            with open(self.DEFAULT_FILE, "w") as f:
                json.dump(self.scores, f, indent=4)
        except Exception as e:
            print(f"Error saving leaderboard.json: {e}")

    def is_high_score(self, mode, score):
        if score <= 0:
            return False
            
        mode_scores = self.scores.get(mode, [])
        if len(mode_scores) < 10:
            return True
            
        # Compare with the lowest score in the top 10
        return score > mode_scores[-1]["score"]

    def add_score(self, mode, name, score):
        if not name:
            name = "Player"
            
        name = name.strip()[:10].upper() # Max 10 chars, uppercase
        
        if mode not in self.scores:
            self.scores[mode] = []
            
        new_entry = {
            "name": name,
            "score": score,
            "date": datetime.now().strftime("%Y-%m-%d")
        }
        
        self.scores[mode].append(new_entry)
        # Sort in descending order of score, then date
        self.scores[mode].sort(key=lambda x: (-x["score"], x["date"]))
        # Keep top 10
        self.scores[mode] = self.scores[mode][:10]
        
        self.save_scores()

    def get_scores(self, mode):
        return self.scores.get(mode, [])
