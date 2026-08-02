import json
from pydantic import BaseModel, Field, ValidationError


class LevelParse(BaseModel):
    width: int
    height: int


class JsonParser(BaseModel):
    highscore_filename: str = Field(default="local_scores.json")
    level: list[LevelParse]
    lives: int = Field(default=3)
    pacgum: int = Field(default=42)
    points_per_pacgum: int = Field(default=10)
    points_per_super_pacgum: int = Field(default=50)
    points_per_ghost: int = Field(default=200)
    seed: int = Field(default=42)
    level_max_time: int = Field(default=90)


class Parser():
    def __init__(self, filename: str) -> None:
        self.filename = filename

    def remove_commit(self, file_name: str) -> str:
        try:
            with open(file_name, "r") as f:
                content = f.readlines()
                clean_content = ""
                for i in content:
                    if "#" in i:
                        clean_content += i[:i.find("#")]
                        clean_content += "\n"
                    elif "//" in i:
                        clean_content += i[:i.find("//")]
                        clean_content += "\n"
                    else:
                        clean_content += i
            return clean_content
        except Exception as e:
            raise Exception(e)

    def parser(self, clean_file: str) -> JsonParser:
        mandadory_key = ("highscore_filename", "level", "lives", "pacgum",
                         "points_per_pacgum", "points_per_super_pacgum",
                         "points_per_ghost", "seed", "level_max_time")
        dict_info = {}
        try:
            valid = json.loads(clean_file)
        except json.JSONDecodeError as e:
            raise Exception(e)
        for k, v in valid.items():
            if k not in mandadory_key:
                print("WARNING: unakhawn key")
                continue
            else:
                dict_info[k] = v
        try:
            return JsonParser(**dict_info)
        except ValidationError as e:
            j = 1
            for i in e.errors():
                if "level" == (i["loc"][0]):
                    raise Exception("level info required for play game")
                if j == 1:
                    print("WARNING: Invalid config values detected. Clamping to safe \
defaults.")
                    j = 0
                print(*i["loc"], end=" ")
                print("missing or not correct")
                dict_info.pop(*i["loc"], None)
            return JsonParser(**dict_info)
