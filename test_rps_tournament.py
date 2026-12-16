"""Unit tests for CSCI210 Rock-Paper-Scissors Tournament Manager."""

from collections import deque
import os
import tempfile
import unittest

from rps_tournament import (
    Player,
    Tournament,
    binary_search,
    merge_sort,
    round_winner,
)


class TestRPSTournament(unittest.TestCase):
    """Comprehensive unit test suite for rps_tournament."""

    def test_round_winner_all_combinations(self):
        """1. Test all 9 move combinations (plus case insensitivity and invalid moves)."""
        # Ties
        self.assertEqual(round_winner("R", "R"), 0)
        self.assertEqual(round_winner("P", "P"), 0)
        self.assertEqual(round_winner("S", "S"), 0)

        # P1 wins
        self.assertEqual(round_winner("R", "S"), 1)
        self.assertEqual(round_winner("P", "R"), 1)
        self.assertEqual(round_winner("S", "P"), 1)

        # P2 wins
        self.assertEqual(round_winner("S", "R"), 2)
        self.assertEqual(round_winner("R", "P"), 2)
        self.assertEqual(round_winner("P", "S"), 2)

        # Case-insensitive & invalid
        self.assertEqual(round_winner("r", "s"), 1)
        with self.assertRaises(ValueError):
            round_winner("X", "R")

    def test_add_player_validation_and_queue(self):
        """2. Test adding players: whitespace stripping, empty/duplicate rejection."""
        t = Tournament()
        p1 = t.add_player("  Alice  ")
        self.assertEqual(p1.name, "Alice")
        self.assertEqual(p1.score, 0)
        self.assertEqual(p1.games_won, 0)
        self.assertEqual(p1.games_played, 0)
        self.assertEqual(list(t.queue), ["Alice"])

        t.add_player("Bob")
        self.assertEqual(list(t.queue), ["Alice", "Bob"])

        with self.assertRaises(ValueError):
            t.add_player("")
        with self.assertRaises(ValueError):
            t.add_player("   ")
        with self.assertRaises(ValueError):
            t.add_player("alice")
        with self.assertRaises(ValueError):
            t.add_player("ALICE")

    def test_game_winner_scoring_and_retention(self):
        """3. Test game winner, scoring, and winner retention with exact queue order."""
        t = Tournament()
        t.add_player("Alice")
        t.add_player("Bob")
        t.add_player("Charlie")

        p1, p2 = t.start_game()
        self.assertEqual((p1, p2), ("Alice", "Bob"))
        self.assertEqual(list(t.queue), ["Charlie"])

        # Bob wins 7 rounds, Alice wins 3 rounds
        for _ in range(7):
            t.play_round("R", "P")  # Bob wins
        for _ in range(3):
            t.play_round("R", "S")  # Alice wins

        self.assertFalse(t.in_game)
        self.assertEqual(t.leaderboard["Alice"].score, 3)
        self.assertEqual(t.leaderboard["Alice"].games_won, 0)
        self.assertEqual(t.leaderboard["Alice"].games_played, 1)

        self.assertEqual(t.leaderboard["Bob"].score, 7)
        self.assertEqual(t.leaderboard["Bob"].games_won, 1)
        self.assertEqual(t.leaderboard["Bob"].games_played, 1)

        # Winner Bob stays as current_p1; loser Alice goes to back of queue after Charlie
        self.assertEqual(t.current_p1, "Bob")
        self.assertEqual(list(t.queue), ["Charlie", "Alice"])

        # Next game pairs Bob (P1) vs Charlie (P2)
        next_p1, next_p2 = t.start_game()
        self.assertEqual((next_p1, next_p2), ("Bob", "Charlie"))
        self.assertEqual(list(t.queue), ["Alice"])

    def test_tied_game_retention_and_stats(self):
        """4. Test tied game: P1 stays, P2 goes to back of queue, games_won unchanged."""
        t = Tournament()
        t.add_player("Alice")
        t.add_player("Bob")
        t.add_player("Charlie")

        t.start_game()
        # 5 wins each -> tie game
        for _ in range(5):
            t.play_round("R", "S")  # Alice
        for _ in range(5):
            t.play_round("R", "P")  # Bob

        self.assertFalse(t.in_game)
        self.assertEqual(t.leaderboard["Alice"].games_won, 0)
        self.assertEqual(t.leaderboard["Bob"].games_won, 0)
        self.assertEqual(t.leaderboard["Alice"].games_played, 1)
        self.assertEqual(t.leaderboard["Bob"].games_played, 1)
        self.assertEqual(t.current_p1, "Alice")
        self.assertEqual(list(t.queue), ["Charlie", "Bob"])

    def test_undo_functionality(self):
        """5. Test mid-game undo, score rollback, and ValueError when nothing to undo."""
        t = Tournament()
        t.add_player("Alice")
        t.add_player("Bob")

        # Undo before game starts raises ValueError
        with self.assertRaises(ValueError):
            t.undo_last_round()

        t.start_game()
        # Undo at round 1 before any round played raises ValueError
        with self.assertRaises(ValueError):
            t.undo_last_round()

        t.play_round("R", "S")  # Round 1: Alice wins
        t.play_round("R", "R")  # Round 2: Tie
        self.assertEqual(t.round_num, 3)
        self.assertEqual(t.leaderboard["Alice"].score, 1)

        # Undo round 2 (tie)
        undone_tie = t.undo_last_round()
        self.assertIsNone(undone_tie)
        self.assertEqual(t.round_num, 2)
        self.assertEqual(t.leaderboard["Alice"].score, 1)

        # Undo round 1 (Alice win)
        undone_alice = t.undo_last_round()
        self.assertEqual(undone_alice, "Alice")
        self.assertEqual(t.round_num, 1)
        self.assertEqual(t.leaderboard["Alice"].score, 0)

        # Nothing left to undo
        with self.assertRaises(ValueError):
            t.undo_last_round()

        # Finish all 10 rounds; finished game cannot be undone
        for _ in range(10):
            t.play_round("R", "R")
        self.assertFalse(t.in_game)
        with self.assertRaises(ValueError):
            t.undo_last_round()

    def test_leaderboard_views_and_tie_breaking(self):
        """6. Test by_name() and by_score() including score tie broken A-Z."""
        t = Tournament()
        t.add_player("charlie")
        t.add_player("Alice")
        t.add_player("bob")

        t.leaderboard["charlie"].score = 5
        t.leaderboard["Alice"].score = 5
        t.leaderboard["bob"].score = 8

        by_name_names = [p.name for p in t.by_name()]
        self.assertEqual(by_name_names, ["Alice", "bob", "charlie"])

        by_score_names = [p.name for p in t.by_score()]
        self.assertEqual(by_score_names, ["bob", "Alice", "charlie"])

    def test_custom_merge_sort_matches_sorted(self):
        """7. Test custom merge_sort output matches Python's sorted()."""
        players = [
            Player("Zoe", score=3),
            Player("amy", score=5),
            Player("Bob", score=5),
            Player("dan", score=1),
            Player("Carl", score=3),
        ]
        key_fn = lambda p: (-p.score, p.name.lower())
        expected = sorted(players, key=key_fn)
        actual = merge_sort(players, key=key_fn)
        self.assertEqual(actual, expected)
        self.assertEqual(merge_sort([], key=key_fn), [])

    def test_top_k_players(self):
        """8. Test top_k for normal k, k > total players, and invalid k <= 0."""
        t = Tournament()
        t.add_player("Alice")
        t.add_player("Bob")
        t.add_player("Charlie")

        t.leaderboard["Alice"].score = 4
        t.leaderboard["Bob"].score = 9
        t.leaderboard["Charlie"].score = 7

        top2 = [p.name for p in t.top_k(2)]
        self.assertEqual(top2, ["Bob", "Charlie"])

        top_all = [p.name for p in t.top_k(10)]
        self.assertEqual(top_all, ["Bob", "Charlie", "Alice"])

        with self.assertRaises(ValueError):
            t.top_k(0)
        with self.assertRaises(ValueError):
            t.top_k(-3)
        with self.assertRaises(ValueError):
            t.top_k(True)

    def test_find_player_binary_search(self):
        """9. Test custom binary search via find_player (case-insensitive & missing)."""
        t = Tournament()
        t.add_player("Zoe")
        t.add_player("Alice")
        t.add_player("Bob")

        found = t.find_player("  aLiCe ")
        self.assertIsNotNone(found)
        self.assertEqual(found.name, "Alice")

        self.assertIsNone(t.find_player("Diana"))
        self.assertIsNone(t.find_player("   "))
        self.assertIsNone(binary_search([], "Alice"))

    def test_save_and_load_round_trip(self):
        """10. Test saving and loading into a fresh Tournament instance."""
        t1 = Tournament()
        t1.add_player("Alice")
        t1.add_player("Bob")
        t1.add_player("Charlie")

        t1.start_game()
        for _ in range(6):
            t1.play_round("R", "S")  # Alice wins 6
        for _ in range(4):
            t1.play_round("R", "P")  # Bob wins 4

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
            tmp_path = tmp.name

        try:
            t1.save(tmp_path)

            t2 = Tournament()
            t2.load(tmp_path)

            self.assertEqual(set(t2.leaderboard.keys()), set(t1.leaderboard.keys()))
            for name, p1 in t1.leaderboard.items():
                p2 = t2.leaderboard[name]
                self.assertEqual(p2.name, p1.name)
                self.assertEqual(p2.score, p1.score)
                self.assertEqual(p2.games_won, p1.games_won)
                self.assertEqual(p2.games_played, p1.games_played)

            self.assertEqual(t2.queue, deque(["Charlie", "Bob"]))
            self.assertEqual(t2.current_p1, "Alice")
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
