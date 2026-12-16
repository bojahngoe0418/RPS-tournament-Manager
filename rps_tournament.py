"""CSCI210 Final Project: Rock-Paper-Scissors Tournament Manager (Console Edition)."""

from collections import deque
import heapq
import json
from typing import Callable, Optional


VALID_MOVES = {"R", "P", "S"}
ROUNDS_PER_GAME = 10


def round_winner(move1: str, move2: str) -> int:
    """Determine the winner of a single Rock-Paper-Scissors round.

    Args:
        move1: Player 1 move ('R', 'P', or 'S', case-insensitive).
        move2: Player 2 move ('R', 'P', or 'S', case-insensitive).

    Returns:
        1 if Player 1 wins, 2 if Player 2 wins, or 0 for a tie.

    Raises:
        ValueError: If either move is not 'R', 'P', or 'S'.
    """
    if not isinstance(move1, str) or not isinstance(move2, str):
        raise ValueError("Moves must be strings ('R', 'P', or 'S').")

    m1 = move1.strip().upper()
    m2 = move2.strip().upper()

    if m1 not in VALID_MOVES or m2 not in VALID_MOVES:
        raise ValueError("Invalid move. Allowed moves are 'R', 'P', and 'S'.")

    if m1 == m2:
        return 0

    wins_against = {"R": "S", "P": "R", "S": "P"}
    return 1 if wins_against[m1] == m2 else 2


def merge_sort(items: list, key: Callable) -> list:
    """Sort a list using a custom top-down merge sort.

    Args:
        items: Sequence of items to sort.
        key: Key extraction function used for <= comparisons.

    Returns:
        A new sorted list.
    """
    if len(items) <= 1:
        return list(items)

    mid = len(items) // 2
    left = merge_sort(items[:mid], key)
    right = merge_sort(items[mid:], key)

    merged = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    if i < len(left):
        merged.extend(left[i:])
    if j < len(right):
        merged.extend(right[j:])

    return merged


def binary_search(sorted_players: list, target_name: str) -> Optional["Player"]:
    """Find a Player in a name-sorted list using custom binary search.

    Args:
        sorted_players: List of Player objects sorted case-insensitively A-Z.
        target_name: Player name to search for (case-insensitive).

    Returns:
        Matching Player object if found, otherwise None.
    """
    if not isinstance(target_name, str):
        return None
    target = target_name.strip().lower()
    if not target:
        return None

    low = 0
    high = len(sorted_players) - 1

    while low <= high:
        mid = (low + high) // 2
        mid_name = sorted_players[mid].name.lower()
        if mid_name == target:
            return sorted_players[mid]
        if mid_name < target:
            low = mid + 1
        else:
            high = mid - 1

    return None


class Player:
    """Represents a tournament player and their cumulative statistics."""

    def __init__(
        self,
        name: str,
        score: int = 0,
        games_won: int = 0,
        games_played: int = 0,
    ) -> None:
        self.name = name
        self.score = score
        self.games_won = games_won
        self.games_played = games_played

    def to_dict(self) -> dict:
        """Serialize player statistics into a plain dictionary."""
        return {
            "name": self.name,
            "score": self.score,
            "games_won": self.games_won,
            "games_played": self.games_played,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Player":
        """Reconstruct a Player instance from a plain dictionary."""
        return cls(
            name=data["name"],
            score=int(data.get("score", 0)),
            games_won=int(data.get("games_won", 0)),
            games_played=int(data.get("games_played", 0)),
        )

    def __repr__(self) -> str:
        return (
            f"Player(name={self.name!r}, score={self.score}, "
            f"games_won={self.games_won}, games_played={self.games_played})"
        )


class Tournament:
    """Manages players, challenger queue, games, undo history, and rankings."""

    def __init__(self) -> None:
        self.leaderboard: dict[str, Player] = {}
        self.queue: deque[str] = deque()
        self.current_p1: Optional[str] = None

        # Active game state
        self.in_game: bool = False
        self.game_p1: Optional[str] = None
        self.game_p2: Optional[str] = None
        self.round_num: int = 0
        self.p1_game_score: int = 0
        self.p2_game_score: int = 0
        self.undo_stack: list[Optional[str]] = []

    def add_player(self, name: str) -> Player:
        """Add a new player to the leaderboard and back of the challenger queue."""
        if not isinstance(name, str):
            raise ValueError("Player name must be a string.")

        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Player name cannot be empty.")

        lower_name = clean_name.lower()
        if any(existing.lower() == lower_name for existing in self.leaderboard):
            raise ValueError(f"Player '{clean_name}' already exists.")

        player = Player(clean_name)
        self.leaderboard[clean_name] = player
        self.queue.append(clean_name)
        return player

    def start_game(self) -> tuple[str, str]:
        """Start a new 10-round game using retained P1 (if any) and the queue."""
        if self.in_game:
            raise ValueError("A game is already in progress.")

        if self.current_p1 is None:
            if len(self.queue) < 2:
                raise ValueError("At least 2 players are required to start a game.")
            self.game_p1 = self.queue.popleft()
            self.game_p2 = self.queue.popleft()
        else:
            if len(self.queue) < 1:
                raise ValueError("At least 2 players are required to start a game.")
            self.game_p1 = self.current_p1
            self.game_p2 = self.queue.popleft()

        self.in_game = True
        self.round_num = 1
        self.p1_game_score = 0
        self.p2_game_score = 0
        self.undo_stack = []
        return self.game_p1, self.game_p2

    def play_round(self, move1: str, move2: str) -> int:
        """Play one round of the active game and update scores/undo stack."""
        if not self.in_game or self.game_p1 is None or self.game_p2 is None:
            raise ValueError("No game is currently in progress.")

        outcome = round_winner(move1, move2)
        if outcome == 1:
            winner_name: Optional[str] = self.game_p1
            self.leaderboard[self.game_p1].score += 1
            self.p1_game_score += 1
        elif outcome == 2:
            winner_name = self.game_p2
            self.leaderboard[self.game_p2].score += 1
            self.p2_game_score += 1
        else:
            winner_name = None

        self.undo_stack.append(winner_name)
        self.round_num += 1

        if len(self.undo_stack) >= ROUNDS_PER_GAME:
            self._finish_game()

        return outcome

    def undo_last_round(self) -> Optional[str]:
        """Undo the most recent round in the active game."""
        if not self.in_game:
            raise ValueError("Cannot undo: no active game in progress.")
        if not self.undo_stack:
            raise ValueError("Nothing to undo.")

        last_winner = self.undo_stack.pop()
        if last_winner is not None:
            self.leaderboard[last_winner].score -= 1
            if last_winner == self.game_p1:
                self.p1_game_score -= 1
            elif last_winner == self.game_p2:
                self.p2_game_score -= 1

        self.round_num -= 1
        return last_winner

    def _finish_game(self) -> None:
        """Finalize stats and update winner retention/queue after round 10."""
        assert self.game_p1 is not None and self.game_p2 is not None
        p1 = self.leaderboard[self.game_p1]
        p2 = self.leaderboard[self.game_p2]

        p1.games_played += 1
        p2.games_played += 1

        if self.p1_game_score > self.p2_game_score:
            p1.games_won += 1
            self.current_p1 = self.game_p1
            self.queue.append(self.game_p2)
        elif self.p2_game_score > self.p1_game_score:
            p2.games_won += 1
            self.current_p1 = self.game_p2
            self.queue.append(self.game_p1)
        else:
            # Tied game: P1 stays, P2 goes to the back of the queue.
            self.current_p1 = self.game_p1
            self.queue.append(self.game_p2)

        self.in_game = False
        self.undo_stack = []

    def by_name(self) -> list[Player]:
        """Return players sorted A-Z case-insensitively."""
        return sorted(self.leaderboard.values(), key=lambda p: p.name.lower())

    def by_score(self) -> list[Player]:
        """Return players sorted by score descending (ties broken A-Z)."""
        key_fn = lambda p: (-p.score, p.name.lower())
        result = merge_sort(list(self.leaderboard.values()), key=key_fn)
        assert result == sorted(self.leaderboard.values(), key=key_fn)
        return result

    def top_k(self, k: int) -> list[Player]:
        """Return the top k players using a min-heap."""
        if isinstance(k, bool) or not isinstance(k, int) or k <= 0:
            raise ValueError("k must be a positive integer.")

        heap: list[tuple[int, str, str]] = []
        for player in self.leaderboard.values():
            heapq.heappush(heap, (-player.score, player.name.lower(), player.name))

        limit = min(k, len(heap))
        top_players: list[Player] = []
        for _ in range(limit):
            _, _, name = heapq.heappop(heap)
            top_players.append(self.leaderboard[name])
        return top_players

    def find_player(self, name: str) -> Optional[Player]:
        """Find a player by name using custom binary search on by_name()."""
        if not isinstance(name, str) or not name.strip():
            return None
        return binary_search(self.by_name(), name)

    def save(self, filename: str) -> None:
        """Save players, queue, and retained P1 to a JSON file."""
        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("Filename cannot be empty.")

        data = {
            "players": [p.to_dict() for p in self.leaderboard.values()],
            "queue": list(self.queue),
            "current_p1": self.current_p1,
        }
        with open(filename.strip(), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def load(self, filename: str) -> None:
        """Load players, queue, and retained P1 from a JSON file."""
        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("Filename cannot be empty.")

        with open(filename.strip(), "r", encoding="utf-8") as f:
            data = json.load(f)

        if not isinstance(data, dict) or "players" not in data or "queue" not in data:
            raise ValueError("Invalid tournament save file format.")

        new_leaderboard: dict[str, Player] = {}
        for item in data["players"]:
            player = Player.from_dict(item)
            new_leaderboard[player.name] = player

        self.leaderboard = new_leaderboard
        self.queue = deque(data["queue"])
        self.current_p1 = data.get("current_p1")

        # Reset any active game state
        self.in_game = False
        self.game_p1 = None
        self.game_p2 = None
        self.round_num = 0
        self.p1_game_score = 0
        self.p2_game_score = 0
        self.undo_stack = []


def _format_table(title: str, players: list[Player]) -> str:
    """Format a list of Player objects as an aligned text table."""
    lines = [f"\n{title}"]
    if not players:
        lines.append("  (No players registered)")
        return "\n".join(lines)

    name_width = max(12, max(len(p.name) for p in players) + 2)
    header = (
        f"{'Name':<{name_width}} {'Score':>7} {'Games Won':>11} {'Games Played':>14}"
    )
    divider = "-" * len(header)
    lines.append(divider)
    lines.append(header)
    lines.append(divider)
    for p in players:
        lines.append(
            f"{p.name:<{name_width}} {p.score:>7} {p.games_won:>11} {p.games_played:>14}"
        )
    lines.append(divider)
    return "\n".join(lines)


def _prompt_move(player_name: str) -> str:
    """Prompt a player for R/P/S or U (undo), re-prompting on invalid input."""
    while True:
        raw = input(f"  {player_name} move (R/P/S, or U to undo): ").strip().upper()
        if raw == "U" or raw in VALID_MOVES:
            return raw
        print("  Invalid input. Enter R (Rock), P (Paper), S (Scissors), or U (Undo).")


def _play_game_ui(tournament: Tournament) -> None:
    """Interactive console loop for playing a 10-round game."""
    try:
        p1_name, p2_name = tournament.start_game()
    except ValueError as err:
        print(f"Error: {err}")
        return

    print(f"\nStarting 10-Round Match: {p1_name} (P1) vs {p2_name} (P2)")

    while tournament.in_game:
        print(
            f"\n--- Round {tournament.round_num}/{ROUNDS_PER_GAME} "
            f"({p1_name}: {tournament.p1_game_score} | {p2_name}: {tournament.p2_game_score}) ---"
        )
        m1 = _prompt_move(p1_name)
        if m1 == "U":
            try:
                undone_winner = tournament.undo_last_round()
                label = undone_winner if undone_winner else "Tie"
                print(f"  Undid last round (previous winner: {label}). Replaying round.")
            except ValueError as err:
                print(f"  Error: {err}")
            continue

        m2 = _prompt_move(p2_name)
        if m2 == "U":
            try:
                undone_winner = tournament.undo_last_round()
                label = undone_winner if undone_winner else "Tie"
                print(
                    f"  Discarded {p1_name}'s move and undid last round "
                    f"(previous winner: {label}). Replaying round."
                )
            except ValueError as err:
                print(f"  Error: {err}")
            continue

        try:
            outcome = tournament.play_round(m1, m2)
        except ValueError as err:
            print(f"  Error: {err}")
            continue

        if outcome == 1:
            print(f"  -> {p1_name} wins the round!")
        elif outcome == 2:
            print(f"  -> {p2_name} wins the round!")
        else:
            print("  -> Tie round! (0 points)")

    # Game finished
    print("\n=== Match Complete ===")
    print(f"Final Match Score: {p1_name} {tournament.p1_game_score} - {tournament.p2_game_score} {p2_name}")
    if tournament.p1_game_score > tournament.p2_game_score:
        print(f"Match Winner: {p1_name} (stays as P1)")
    elif tournament.p2_game_score > tournament.p1_game_score:
        print(f"Match Winner: {p2_name} (becomes P1)")
    else:
        print(f"Match Tied! {p1_name} stays as P1; {p2_name} returns to back of queue.")


def main() -> None:
    """Run the Rock-Paper-Scissors Tournament Manager console menu."""
    tournament = Tournament()

    menu = (
        "\n=== Rock-Paper-Scissors Tournament Manager ===\n"
        "1. Add player\n"
        "2. Play next game\n"
        "3. Show leaderboard (by name & by score)\n"
        "4. Top k players\n"
        "5. Find player\n"
        "6. Save\n"
        "7. Load\n"
        "8. Quit"
    )

    while True:
        print(menu)
        choice = input("Select an option (1-8): ").strip()

        if choice == "1":
            name = input("Enter player name: ")
            try:
                player = tournament.add_player(name)
                print(f"Added player '{player.name}' to the challenger queue.")
            except ValueError as err:
                print(f"Error: {err}")

        elif choice == "2":
            _play_game_ui(tournament)

        elif choice == "3":
            print(_format_table("Leaderboard (By Name A-Z)", tournament.by_name()))
            print(_format_table("Leaderboard (By Score High-Low)", tournament.by_score()))

        elif choice == "4":
            raw_k = input("Enter k (positive integer): ").strip()
            try:
                k = int(raw_k)
                top_players = tournament.top_k(k)
                print(_format_table(f"Top {k} Players", top_players))
            except ValueError as err:
                print(f"Error: Invalid k ({err}). Please enter a positive integer.")

        elif choice == "5":
            query = input("Enter player name to find: ")
            player = tournament.find_player(query)
            if player is None:
                print("Player not found.")
            else:
                print(_format_table("Player Found", [player]))

        elif choice == "6":
            filename = input("Enter filename to save (e.g., tournament.json): ")
            try:
                tournament.save(filename)
                print(f"Tournament saved to '{filename.strip()}'.")
            except (ValueError, OSError) as err:
                print(f"Error saving file: {err}")

        elif choice == "7":
            filename = input("Enter filename to load (e.g., tournament.json): ")
            try:
                tournament.load(filename)
                print(f"Tournament loaded from '{filename.strip()}'.")
            except (ValueError, OSError, json.JSONDecodeError) as err:
                print(f"Error loading file: {err}")

        elif choice == "8":
            print("Goodbye!")
            break

        else:
            print("Invalid choice. Please enter a number from 1 to 8.")


if __name__ == "__main__":
    main()
