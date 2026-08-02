# Project Progress Tracker: Pac-Man

## 1. Project Overview
- **Ultimate Goal:** Recreate the classic Pac-Man arcade game in Python using Object-Oriented Programming, a graphical library (MLX or equivalent), and a modular architecture. The final product must be robust, feature a persistent highscore system, integrate an external maze generator, and be deployable to a public gaming platform (e.g., Itch.io).
- **Learning Objectives:** 
  - Master robust error handling and configuration parsing (no tracebacks).
  - Integrate and adapt to external third-party packages (`A-Maze-ing`).
  - Implement state machines for UI and game loops.
  - Apply project management methodologies (tracking, risk analysis, documentation).

## 2. Master Plan (Roadmap)
1. **Phase 1: Foundation & Setup** – Git initialization, virtual environment, `Makefile` (install, run, debug, clean, lint), and `flake8`/`mypy` configuration.
2. **Phase 2: Configuration & Robustness** – JSON parser with comment support, strict type checking, and graceful fallback to safe defaults (No tracebacks).
3. **Phase 3: Maze Generator Integration** – Adapt to the assigned `A-Maze-ing` package interface (`PERECT=False`) and handle generation failures cleanly.
4. **Phase 4: Core Game Loop & UI** – Implement MLX (or equivalent) state machine: Main Menu, In-Game HUD, Pause Menu, and Game Over/Victory screens.
5. **Phase 5: Game Mechanics** – Player movement (WASD/Arrows), collision detection, Ghost AI (chase/flee/respawn), and Pacgum/Super-pacgum logic.
6. **Phase 6: Highscore System** – Persistent storage (JSON), input validation (max 10 chars, alphanumeric), and Top 10 display.
7. **Phase 7: Polish & Cheat Mode** – Implement evaluation-friendly cheats (invincibility, level skip, ghost freeze) and game progression (lives, timer).
8. **Phase 8: Documentation & Packaging** – Finalize `README.md` (per subject rules), compile project management evidence, and create a deployable build.

## 3. Current Status
- **Active Phase:** Phase 2 (Configuration & Robustness - Parser Module).
- **Completion:** ~80% of Phase 2. The core Pydantic models and comment-stripping logic are built. Granular fallback logic (popping invalid keys) is implemented.
- **Blockers:** None. The remaining issues are minor logical traps that need to be adjusted to strictly comply with the "clamp and continue" rule.

## 4. Error Log & Resolutions (Parser Module)
During the development of the `Parser` class, the following critical traps were identified and resolved conceptually to prevent Python tracebacks:

| # | Error / Trap | Cause | Resolution Concept |
|---|--------------|-------|-------------------|
| 1 | `UnboundLocalError` | `valid` variable was referenced in a `for` loop after `json.loads()` failed in a `try` block, without halting execution. | Assign a safe fallback (`valid = {}`) or immediately `return JsonParser()` inside the `except json.JSONDecodeError` block. |
| 2 | Pydantic `ValidationError` (Loop) | `level: list[LevelParse]` lacked a default value. When popped due to invalid data, Pydantic crashed on the second instantiation attempt. | Add `level: list[LevelParse] = Field(default_factory=list)` to the `JsonParser` class. |
| 3 | `TypeError` on `json.loads` | `remove_commit` implicitly returned `None` on file read errors, which was passed to `json.loads()`. | Modify `remove_commit` to `return "{}"` (empty JSON string) in its `except` block. |
| 4 | `AttributeError` on `.errors()` | Catching generic `Exception` and calling `e.errors()` crashes if the error is not a Pydantic `ValidationError`. | Import `ValidationError` from `pydantic` and catch it specifically: `except ValidationError as e:`. |
| 5 | Rule Violation (Traceback) | Using `raise Exception(...)` for missing files or invalid JSON halts the program, violating the "clamp to safe defaults and continue" rule. | Replace `raise` with `print("WARNING: ...")` and return a default `JsonParser()` instance. |
| 6 | Syntax Error | Malformed text appended to the end of the `parser` method during previous edits. | Removed the malformed string to allow Python to parse the file. |

## 5. Next Steps
1. **Immediate Action:** Apply the 5 resolution concepts from the Error Log to the `parsing.py` file. 
2. **Testing:** Run `python3 pacman.py config.json` with a deliberately broken config file (e.g., `"seed": "hh"`, missing `level` key, or a file with only comments). Verify that it prints a warning and outputs the default `JsonParser` values **without any traceback**.
3. **Phase Transition:** Once the parser is fully robust and passes `mypy` and `flake8`, move to **Phase 3: Maze Generator Integration**.

## 6. Project Management Notes
- **Team/Organization:** [Add your name/login here]
- **Tools Used:** Python 3.10+, Pydantic, `json`, `pytest` (planned for testing).
- **Risk Mitigation:** The granular `pop()` logic ensures that a single typo in the config file does not ruin the entire game configuration, directly addressing the subject's fault-tolerance requirement.