"""Main entry point for the Pac-Man game application."""

import sys
from parsing import Parser
from level_builder import LevelBuilder, Render
from secret_maze import LevelBuilder as Builder
from secret_maze import Render as Ren


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            print("Usage: python3 pac-man.py <config.json>")
            sys.exit(1)
            
        file_name = sys.argv[1]
        parser_instance = Parser(file_name)
        clean_content = parser_instance.remove_commit(parser_instance.filename)
        
        print("Select your preferred mode:")
        print("1/ Normal mode")
        print("2/ Alternative mode")
        mode = input()
        
        data = parser_instance.parser(clean_content)
        
        if mode in ("1", "2"):
            if mode == "1":
                level = LevelBuilder(data, 0)
                render = Render(data, level)
                render.run()
            else:
                level_alt = Builder(data, 0)
                render_alt = Ren(data, level_alt)
                render_alt.run()
    except (Exception, KeyboardInterrupt) as e:
        print(e)