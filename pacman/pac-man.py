from parsing import Parser
from level_builder import LevelBuilder, Render


if __name__ == "__main__":
    i = Parser("config.json")
    c = i.remove_commit(i.filename)
    try:
        data = i.parser(c)
        for i in range(len(data.level)):
            level = LevelBuilder(data, i)
            render = Render(data, level)
            render.run()
        # level = LevelBuilder(data, 0)
    except Exception as e:
        print(e)
