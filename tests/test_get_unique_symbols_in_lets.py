import unittest

import numpy as np

from rp_expr import RpExprParser, get_unique_symbols_in_lets, reachable_symbols
from rp_expr.rp_expr import LetsListTokenRpExpr


class TestGetUniqueSymbolsInLets(unittest.TestCase):
    def test_returned_dict_keys_match_previous_sets(self):
        expr, _ = RpExprParser(window_size=8)([[0, 1] * 5, [0, 1] * 4])
        counts = get_unique_symbols_in_lets(expr)
        self.assertIsInstance(counts, list)
        self.assertEqual(len(counts), len(expr.body_rp_expr))
        roots = [int(body[0]) for body in expr.body_rp_expr]
        for root, token_counts in zip(roots, counts):
            self.assertIsInstance(token_counts, dict)
            self.assertEqual(
                token_counts.keys(), reachable_symbols(expr, root) - set(roots)
            )
            self.assertTrue(all(isinstance(token, int) for token in token_counts))
            self.assertTrue(all(isinstance(count, int) and count > 0
                                for count in token_counts.values()))

    def test_occurrences_are_counted_per_sequence(self):
        expr, _ = RpExprParser(window_size=8)([[0, 1] * 5, [0, 1] * 4])
        left, right = get_unique_symbols_in_lets(expr)
        self.assertEqual(left, {0: 5, 1: 5, 2: 1, 3: 2})
        self.assertEqual(right, {0: 4, 1: 4, 2: 1, 3: 1})
        self.assertEqual(left.keys() ^ right.keys(), set())
        self.assertNotEqual(left, right)

    def test_counts_follow_nested_symbol_references(self):
        # 2 = (0, 1); 3 = (2, 2); root 4 = (3, 2).
        expr = LetsListTokenRpExpr(
            symbol_token_ids=[2, 3, 4],
            symbol_token_tensors=[np.array(x, dtype=np.int64)
                                  for x in [[0, 1], [2, 2], [3, 2]]],
            body_rp_expr=[np.array([4], dtype=np.int64)],
        )
        self.assertEqual(
            get_unique_symbols_in_lets(expr), [{0: 3, 1: 3, 2: 3, 3: 1}]
        )

    def test_all_roots_are_excluded_but_descendants_still_count(self):
        # 2 is one body's root and also occurs twice in root 3.
        expr = LetsListTokenRpExpr(
            symbol_token_ids=[2, 3],
            symbol_token_tensors=[np.array(x, dtype=np.int64)
                                  for x in [[0, 1], [2, 2]]],
            body_rp_expr=[np.array([2], dtype=np.int64),
                          np.array([3], dtype=np.int64)],
        )
        self.assertEqual(get_unique_symbols_in_lets(expr),
                         [{0: 1, 1: 1}, {0: 2, 1: 2}])

    def test_empty_sequences(self):
        expr, _ = RpExprParser(window_size=8)([[], []])
        self.assertEqual(get_unique_symbols_in_lets(expr), [{}, {}])

    def test_single_primitive_counts_are_separate(self):
        expr, _ = RpExprParser(window_size=8)([[0], [0]])
        counts = get_unique_symbols_in_lets(expr)
        self.assertEqual(counts, [{0: 1}, {0: 1}])
        self.assertIsNot(counts[0], counts[1])

    def test_one_empty_sequence(self):
        expr, _ = RpExprParser(window_size=8)([[], [0]])
        self.assertEqual(get_unique_symbols_in_lets(expr), [{}, {0: 1}])

    def test_unfolded_body_counts_repeated_primitives(self):
        expr = LetsListTokenRpExpr(
            symbol_token_ids=[],
            symbol_token_tensors=[],
            body_rp_expr=[np.array([0, 1, 0], dtype=np.int64)],
        )
        self.assertEqual(get_unique_symbols_in_lets(expr), [{0: 2, 1: 1}])

    def test_multiple_sequences_preserve_input_order(self):
        expr = LetsListTokenRpExpr(
            symbol_token_ids=[2],
            symbol_token_tensors=[np.array([0, 1] * 3, dtype=np.int64)],
            body_rp_expr=[np.array(x, dtype=np.int64) for x in [[0], [], [2]]],
        )
        counts = get_unique_symbols_in_lets(expr)
        self.assertEqual(counts[0], {0: 1})
        self.assertEqual(counts[1], {})
        self.assertEqual(counts[2][0], 3)
        self.assertEqual(counts[2][1], 3)

    def test_no_input_bodies(self):
        expr = LetsListTokenRpExpr([], [], [])
        self.assertEqual(get_unique_symbols_in_lets(expr), [])


if __name__ == "__main__":
    unittest.main()
