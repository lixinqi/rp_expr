import unittest

from rp_expr import RpExprParser, reachable_symbols


class TestReachableSymbols(unittest.TestCase):
    def test_reachable_symbols(self):
        # Second sequence [0, 1] * 4 is a strict prefix of [0, 1] * 5, so
        # roots[1] may be folded inside roots[0], while roots[0] is never
        # reachable from roots[1].
        expr, _ = RpExprParser(window_size=8)([[0, 1] * 5, [0, 1] * 4])
        roots = [int(body[0]) for body in expr.body_rp_expr]
        left = reachable_symbols(expr, roots[0])
        right = reachable_symbols(expr, roots[1])
        self.assertIn(roots[0], left)
        self.assertIn(roots[1], right)
        self.assertNotIn(roots[0], right)

    def test_reachable_symbols_disjoint_roots(self):
        expr, _ = RpExprParser(window_size=8)([[0, 1] * 5, [0, 2] * 5])
        roots = [int(body[0]) for body in expr.body_rp_expr]
        left = reachable_symbols(expr, roots[0])
        right = reachable_symbols(expr, roots[1])
        self.assertIn(roots[0], left)
        self.assertIn(roots[1], right)
        self.assertNotIn(roots[1], left)
        self.assertNotIn(roots[0], right)


if __name__ == "__main__":
    unittest.main()
