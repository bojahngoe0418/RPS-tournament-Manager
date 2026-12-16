# CSCI210 Final Project: Rock-Paper-Scissors Tournament Manager (Console Edition)

## 1. Project Overview

The **Rock-Paper-Scissors Tournament Manager** is a Python 3.9+ console application built exclusively with the Python standard library (`collections`, `heapq`, `json`, `unittest`, `typing`). It manages a multi-player Rock-Paper-Scissors tournament using classic data structures and algorithms—including hash tables, FIFO queues, LIFO stacks, custom merge sort, min-heaps, and custom binary search—while enforcing strict separation of concerns between domain logic and console I/O.

### Project Files
- `rps_tournament.py` — Core domain classes (`Player`, `Tournament`), algorithm helpers (`round_winner`, `merge_sort`, `binary_search`), and the interactive console menu (`main()`).
- `test_rps_tournament.py` — `unittest.TestCase` suite with 10 automated unit tests.
- `REPORT_NOTES.md` — Detailed project documentation, architecture diagram, complexity analysis, and user manual.
- `project_diagram.jpg` — System architecture, operational flow, and data structures diagram.

---

## 2. Project Architecture & Operational Flow Diagram

![CSCI210 Rock-Paper-Scissors Tournament Manager Diagram](./project_diagram.jpg)

---

## 3. Architectural Separation of Concerns

The codebase is structured into three distinct layers:

1. **Console Menu / CLI (`rps_tournament.py: main()`, `_play_game_ui()`, `_prompt_move()`, `_format_table()`)**
   - Owns all `input()`, `print()`, table formatting, and user-facing error handling (`try / except`).
   - Validates menu selections and handles `U` (undo) input mid-round by discarding any move already entered in the current round.
2. **Domain Model & Algorithms (`rps_tournament.py: Player, Tournament, round_winner, merge_sort, binary_search`)**
   - Never calls `input()` or `print()`.
   - Maintains tournament state (`self.leaderboard`, `self.queue`, `self.undo_stack`, `self.current_p1`, and active match counters).
   - Signals invalid operations (empty/duplicate player names, `< 2` players to start, invalid moves, invalid `k`, nothing to undo, or invalid save format) by raising `ValueError`, or letting file I/O errors propagate to the CLI layer.
3. **Unit Testing Suite (`test_rps_tournament.py: TestRPSTournament`)**
   - Calls `Tournament` and helper functions directly without mocking `input()` or `print()`, verifying correctness, edge cases, and exception behavior.

---

## 4. Data Structures & Algorithms

| Component | Implementation | Role in System |
| :--- | :--- | :--- |
| **Leaderboard** | `dict[str, Player]` (`self.leaderboard`) | Single source of truth mapping canonical player names to `Player` objects for $O(1)$ average lookup and score updates. |
| **Challenger Queue** | `collections.deque` (`self.queue`) | FIFO waiting list (`append` / `popleft`). Avoids $O(n)$ `list.pop(0)` shifts. |
| **Undo Stack** | `list[Optional[str]]` (`self.undo_stack`) | LIFO stack (`append` / `pop`) reset at the start of each game; stores each round's winner name or `None` for ties. |
| **By-Name View** | `sorted(..., key=lambda p: p.name.lower())` | Returns players sorted A–Z case-insensitively using Python's Timsort. |
| **By-Score View** | Custom `merge_sort(items, key)` | Top-down recursive merge sort comparing `(-p.score, p.name.lower())` with `<=` for stability; verified via `assert` against `sorted()`. |
| **Top-$k$ Players** | `heapq` min-heap | Pushes `(-p.score, p.name.lower(), p.name)` tuples and pops $\min(k, n)$ times to return the top $k$ players in ranked order. |
| **Find Player** | Custom `binary_search(sorted_players, name)` | Binary search over `by_name()` comparing `p.name.lower()` against `name.strip().lower()`. |
| **Persistence** | `json.dump` / `json.load` | Serializes and reconstructs `self.leaderboard`, `self.queue`, and `self.current_p1`. |

---

## 5. Game Rules & Operational Flow

1. **Player Registration (`add_player`)**
   - Strips leading/trailing whitespace, rejects empty strings, and rejects case-insensitive duplicates (e.g., `"ann"` is rejected if `"Ann"` exists).
   - Initializes `score = 0`, `games_won = 0`, `games_played = 0`, adds the `Player` to `self.leaderboard`, and appends the name to `self.queue`.
2. **Match Start & Winner Retention (`start_game`)**
   - First match pops 2 players from the front of `self.queue` (`P1` and `P2`).
   - Subsequent matches retain `self.current_p1` as `P1` and pop the next challenger from `self.queue` as `P2`.
   - Raises `ValueError` if fewer than 2 total players are available (queue `< 2` initially, or queue `< 1` when `current_p1` is set).
3. **10-Round Match & Undo (`play_round`, `undo_last_round`)**
   - Each game lasts **10 rounds**. Ties count as a round and award `0` points.
   - `round_winner(move1, move2)` accepts `R`, `P`, `S` (case-insensitive) and returns `1` (P1 wins), `2` (P2 wins), or `0` (tie).
   - Typing `U` during a round discards any move already entered in the current round, pops the last round from `self.undo_stack`, subtracts `1` from that round winner's cumulative and match score (if not a tie), and decrements `round_num` so the undone round is replayed.
   - Undo is repeatable back to Round 1; calling `undo_last_round()` with an empty stack or after a game has finished raises `ValueError`.
4. **Match Completion (`_finish_game`)**
   - Both players receive `+1` `games_played`.
   - If `P1` or `P2` has more round points, that winner receives `+1` `games_won`, stays as `self.current_p1`, and the loser is appended to the back of `self.queue`.
   - On a tied 10-round match, `games_won` is unchanged for both players, `P1` remains `self.current_p1`, and `P2` moves to the back of `self.queue`.

---

## 6. Big-O Time Complexity Table

Let $n$ be the number of registered players in the tournament.

| Operation | Method / Function | Time Complexity | Space Complexity | Explanation |
| :--- | :--- | :--- | :--- | :--- |
| **Add player** | `Tournament.add_player(name)` | $O(n)$ | $O(1)$ | Scans `self.leaderboard` keys for case-insensitive duplicates ($O(n)$), then inserts into `dict` ($O(1)$ avg) and appends to `collections.deque` ($O(1)$). |
| **Start game** | `Tournament.start_game()` | $O(1)$ | $O(1)$ | Pops 1 or 2 names from `collections.deque` via `popleft()` and resets match counters and `undo_stack`. |
| **Play round** | `Tournament.play_round(m1, m2)` | $O(1)$ | $O(1)$ | Evaluates `round_winner` ($O(1)$), updates `self.leaderboard` `dict` ($O(1)$ avg), appends to `undo_stack` ($O(1)$), and updates `deque` on round 10 ($O(1)$). |
| **Undo** | `Tournament.undo_last_round()` | $O(1)$ | $O(1)$ | Pops from `undo_stack` (`list.pop()`, $O(1)$), decrements `round_num`, and updates the winner's score in `self.leaderboard` ($O(1)$ avg). |
| **Leaderboard by name** | `Tournament.by_name()` | $O(n \log n)$ | $O(n)$ | Sorts $n$ `Player` objects using Python's `sorted()` (Timsort). |
| **Leaderboard by score** | `Tournament.by_score()` | $O(n \log n)$ | $O(n)$ | Sorts $n$ `Player` objects using custom top-down `merge_sort`. |
| **Top-$k$ players** | `Tournament.top_k(k)` | $O(n \log n)$ | $O(n)$ | Pushes $n$ tuples onto a `heapq` min-heap ($O(n \log n)$) and pops $\min(k, n)$ times ($O(\min(k, n) \log n)$). |
| **Find player (Binary Search)** | `Tournament.find_player(name)` / `binary_search` | $O(n \log n)$ overall / $O(\log n)$ search | $O(n)$ / $O(1)$ | `binary_search` runs in $O(\log n)$ on a sorted list; `find_player` calls `by_name()` ($O(n \log n)$) to build the sorted list. |
| **Find player (Dictionary Lookup)** | `self.leaderboard[name]` | $O(1)$ average | $O(1)$ | Direct hash-table lookup by exact player name key ($O(n)$ worst-case on hash collisions). |
| **Save / Load** | `Tournament.save(file)` / `Tournament.load(file)` | $O(n)$ | $O(n)$ | Serializes or reconstructs all $n$ `Player` records, the challenger queue (at most $n$ names), and `current_p1` via JSON. |

---

## 7. Short User Manual

### Prerequisites
- Python 3.9 or higher (standard library only; no external packages required).

### Step 1: Navigate to the Project Folder
```powershell
cd C:\Users\goura\Desktop\INFINIZY\rps_tournament_manager
```

### Step 2: Run the Unit Test Suite
```powershell
python test_rps_tournament.py
```
*(On macOS/Linux, use `python3 test_rps_tournament.py`.)*

### Step 3: Run the Interactive Console Application
```powershell
python rps_tournament.py
```
*(On macOS/Linux, use `python3 rps_tournament.py`.)*

### Step 4: Menu Options Reference
1. **Add player**: Enter a unique, non-empty player name (whitespace is trimmed).
2. **Play next game**: Plays a 10-round match (`R`, `P`, `S`, or `U` to undo the last round).
3. **Show leaderboard**: Displays aligned tables sorted by Name (A–Z) and by Score (High–Low).
4. **Top k players**: Prompts for a positive integer `k` and displays the top `k` players.
5. **Find player**: Searches case-insensitively using custom binary search and displays stats.
6. **Save**: Saves players, queue, and retained Player 1 to a JSON file (e.g., `tournament.json`).
7. **Load**: Restores a tournament from a saved JSON file.
8. **Quit**: Exits the application.

---

## 8. Unit Testing Summary (`test_rps_tournament.py`)

All 10 test methods in `TestRPSTournament` verify the system without console I/O:
1. `test_round_winner_all_combinations` — All 9 `R`/`P`/`S` outcomes, case-insensitivity, and `ValueError` on invalid moves.
2. `test_add_player_validation_and_queue` — Whitespace stripping, empty/whitespace rejection, and case-insensitive duplicate rejection.
3. `test_game_winner_scoring_and_retention` — 10-round match scoring, `games_won`/`games_played`, winner retention as `current_p1`, and exact FIFO queue order.
4. `test_tied_game_retention_and_stats` — Tied 10-round match keeps `P1`, moves `P2` to back of queue, and leaves `games_won` unchanged.
5. `test_undo_functionality` — Mid-game undo, tie undo, score rollback, `ValueError` when empty or before start, and `ValueError` on finished games.
6. `test_leaderboard_views_and_tie_breaking` — `by_name()` and `by_score()` with score ties broken alphabetically.
7. `test_custom_merge_sort_matches_sorted` — Verifies `merge_sort()` matches Python's `sorted()` with the same key.
8. `test_top_k_players` — Normal `k`, `k > total players`, and `ValueError` for `k <= 0` or `bool`.
9. `test_find_player_binary_search` — Case-insensitive lookup, whitespace trimming, and `None` for missing/empty queries.
10. `test_save_and_load_round_trip` — JSON save/load into a fresh `Tournament` instance preserving players, stats, queue order, and `current_p1`.
