import sys
from engine import GameEngine

def main():
    try:
        engine = GameEngine()
        engine.run()
    except Exception as e:
        print(f"An error occurred while running the game: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()