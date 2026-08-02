from mazegenerator import MazeGenerator
from parsing import Parser
import random
from typing import Tuple
from level_builder import LevelBuilder, Render

g = MazeGenerator()
i = Parser("config.json")
c = i.remove_commit(i.filename)
# try:
data = i.parser(c)
# for i in range(len(data.level)):
#     level = LevelBuilder(data, i)

level = LevelBuilder(data, 0)
print(level.ghost_positions)
