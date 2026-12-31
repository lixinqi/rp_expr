import unittest
from unittest.mock import patch

from rp_expr import RpExprParser, get_unique_symbols_in_lets
from rp_expr.rp_expr_passes import FoldTokensPass, RecursiveFoldTokensPass


class TestParserFoldLimit(unittest.TestCase):
    sequences = [[0, 1] * 5, [0, 1] * 4]

    def test_default_limit_is_forwarded_without_extra_first_fold(self):
        parser = RpExprParser()
        self.assertEqual(parser.fold_times, 1024)
        with patch("rp_expr.rp_expr_parser.RecursiveFoldTokensPass") as factory:
            factory.return_value.return_value = (False, None)
            parser(self.sequences)
        self.assertEqual(factory.call_args.kwargs["fold_times"], 1023)

    def test_none_uses_default_limit(self):
        self.assertEqual(RpExprParser(fold_times=None).fold_times, 1024)

    def test_zero_skips_fold_pass_and_returns_original_bodies(self):
        with patch("rp_expr.rp_expr_parser.RecursiveFoldTokensPass") as factory:
            expr, _ = RpExprParser(fold_times=0)(self.sequences)
        factory.assert_not_called()
        self.assertEqual(expr.symbol_token_ids, [])
        self.assertEqual([body.tolist() for body in expr.body_rp_expr], self.sequences)
        self.assertEqual(get_unique_symbols_in_lets(expr),
                         [{0: 5, 1: 5}, {0: 4, 1: 4}])

    def test_small_limits_include_first_fold(self):
        original = FoldTokensPass.__call__
        for limit in [1, 2]:
            with self.subTest(limit=limit):
                with patch.object(FoldTokensPass, "__call__", autospec=True,
                                  side_effect=original) as single_fold:
                    expr, _ = RpExprParser(fold_times=limit)(self.sequences)
                self.assertEqual(single_fold.call_count, limit)
                counts = get_unique_symbols_in_lets(expr)
                self.assertEqual((counts[0][0], counts[1][0]), (5, 4))
                self.assertEqual((counts[0][1], counts[1][1]), (5, 4))

    def test_stops_early_when_no_pattern_can_be_folded(self):
        original = FoldTokensPass.__call__
        with patch.object(FoldTokensPass, "__call__", autospec=True,
                          side_effect=original) as single_fold:
            expr, _ = RpExprParser(fold_times=1024)([[0], [1]])
        self.assertEqual(single_fold.call_count, 1)
        self.assertEqual(get_unique_symbols_in_lets(expr), [{0: 1}, {1: 1}])

    def test_default_preserves_existing_output_for_small_inputs(self):
        default_expr, default_vocab = RpExprParser()(self.sequences)
        explicit_expr, explicit_vocab = RpExprParser(fold_times=1024)(self.sequences)
        self.assertEqual(default_vocab, explicit_vocab)
        self.assertEqual(get_unique_symbols_in_lets(default_expr),
                         get_unique_symbols_in_lets(explicit_expr))

    def test_invalid_limits_are_rejected_at_parser_boundary(self):
        for value in [-1, -1024]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                RpExprParser(fold_times=value)
        for value in [1.5, "1024"]:
            with self.subTest(value=value), self.assertRaises(TypeError):
                RpExprParser(fold_times=value)

    def test_lower_level_default_remains_unchanged(self):
        from rp_expr.rp_expr import TokenIdAllocator
        import sys

        fold_pass = RecursiveFoldTokensPass(TokenIdAllocator())
        self.assertEqual(fold_pass.fold_times, sys.maxsize)


if __name__ == "__main__":
    unittest.main()
