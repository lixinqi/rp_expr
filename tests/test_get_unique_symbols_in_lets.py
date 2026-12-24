import unittest

from rp_expr import RpExprParser, get_unique_symbols_in_lets, reachable_symbols


class TestGetUniqueSymbolsInLets(unittest.TestCase):
    def test_returned_sets_and_occurrences(self):
        expr, _ = RpExprParser(window_size=8)([[0, 1] * 5, [0, 1] * 4])
        sets, occurrences = get_unique_symbols_in_lets(expr)
        self.assertEqual(len(sets), len(expr.body_rp_expr))
        roots = [int(body[0]) for body in expr.body_rp_expr]
        for root, symbols in zip(roots, sets):
            self.assertNotIn(root, symbols)
            self.assertEqual(symbols, reachable_symbols(expr, root) - set(roots))
        self.assertIsInstance(occurrences, dict)
        self.assertTrue(all(isinstance(count, int) for count in occurrences.values()))

    def test_occurrences_count_expanded_token_stream(self):
        expr, _ = RpExprParser(window_size=8)([[0, 1] * 5, [0, 1] * 4])
        sets, occurrences = get_unique_symbols_in_lets(expr)
        roots = [int(body[0]) for body in expr.body_rp_expr]
        for root in roots:
            self.assertEqual(occurrences[root], 1)
        self.assertEqual(occurrences[0], 9)
        self.assertEqual(occurrences[1], 9)
        self.assertEqual(occurrences, {0: 9, 1: 9, 2: 2, 3: 3, roots[0]: 1, roots[1]: 1})

    def test_occurrences_keys_cover_all_sequence_symbols(self):
        expr, _ = RpExprParser(window_size=8)([[0, 1] * 5, [0, 1] * 4])
        sets, occurrences = get_unique_symbols_in_lets(expr)
        union = set().union(*sets)
        self.assertTrue(union.issubset(set(occurrences)))
    def test_empty_sequences(self):
        expr, _ = RpExprParser(window_size=8)([[], []])
        self.assertEqual(get_unique_symbols_in_lets(expr), ([set(), set()], {}))

    def test_single_primitive_counts_are_aggregated(self):
        expr, _ = RpExprParser(window_size=8)([[0], [0]])
        self.assertEqual(get_unique_symbols_in_lets(expr), ([{0}, {0}], {0: 2}))

    def test_one_empty_sequence(self):
        expr, _ = RpExprParser(window_size=8)([[], [0]])
        self.assertEqual(get_unique_symbols_in_lets(expr), ([set(), {0}], {0: 1}))


if __name__ == "__main__":
    unittest.main()
