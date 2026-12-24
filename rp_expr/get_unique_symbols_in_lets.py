import typing as t

from .reachable_symbols import reachable_symbols
from .rp_expr import LetsListTokenRpExpr, TokenId


def _count_token_occurrences(
    expr: LetsListTokenRpExpr,
    symbol_token_ids: t.List[TokenId],
) -> t.Dict[TokenId, int]:
    symbol_token_id_set = set(symbol_token_ids)
    symbol = {
        int(symbol_token_id): [int(child) for child in symbol_token_ids_.tolist()]
        for symbol_token_id, symbol_token_ids_ in zip(
            expr.symbol_token_ids, expr.symbol_token_tensors
        )
    }

    counts: t.Dict[TokenId, int] = {}
    for body_rp_expr in expr.body_rp_expr:
        pending = [int(token) for token in body_rp_expr.tolist()]
        while pending:
            token = pending.pop()
            counts[token] = counts.get(token, 0) + 1
            if token in symbol_token_id_set:
                pending.extend(symbol[token])
    return counts


def get_unique_symbols_in_lets(
    expr: LetsListTokenRpExpr,
) -> t.Tuple[t.List[t.Set[TokenId]], t.Dict[TokenId, int]]:
    """Return per-sequence token sets and per-token occurrence counts.

    The first element holds one set per body in ``expr``; each set contains the
    non-root TokenIds reachable from that body. The second element counts how
    many times each TokenId occurs in the fully expanded bodies.
    """
    symbol_token_ids = [int(token) for token in expr.symbol_token_ids]
    symbol_token_id_set = set(symbol_token_ids)

    root_set: t.Set[TokenId] = set()
    for body_rp_expr in expr.body_rp_expr:
        tokens = [int(token) for token in body_rp_expr.tolist()]
        if len(tokens) == 1 and tokens[0] in symbol_token_id_set:
            root_set.add(tokens[0])

    sets: t.List[t.Set[TokenId]] = []
    for body_rp_expr in expr.body_rp_expr:
        tokens = [int(token) for token in body_rp_expr.tolist()]
        if len(tokens) == 1 and tokens[0] in symbol_token_id_set:
            tokens_set = reachable_symbols(expr, tokens[0])
        else:
            tokens_set = set()
            for token in tokens:
                tokens_set |= reachable_symbols(expr, token)
        sets.append(tokens_set - root_set)

    occurrences = _count_token_occurrences(expr, symbol_token_ids)
    return sets, occurrences
