"""GestureX chalane ke liye: python main.py"""
from gesture.engine import Engine

if __name__ == "__main__":
    try:
        Engine().run()
    except RuntimeError as error:
        raise SystemExit(error)
