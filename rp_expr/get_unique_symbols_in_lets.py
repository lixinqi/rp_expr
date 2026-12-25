from .rp_expr import LetsListTokenRpExpr, TokenId


def get_unique_symbols_in_lets(
    expr: LetsListTokenRpExpr,
) -> list[dict[TokenId, int]]:
    """Return one non-root TokenId occurrence dictionary per input body.

    Keys are the reachable TokenIds excluding all sequence roots. Values count
    occurrences in that body's recursively expanded expression tree, including
    symbol nodes as well as primitives. Counts are not aggregated across bodies.
    """
    symbol = {
        int(token): [int(child) for child in children.tolist()]
        for token, children in zip(
            expr.symbol_token_ids, expr.symbol_token_tensors
        )
    }

    root_set: set[TokenId] = set()
    for body in expr.body_rp_expr:
        tokens = body.tolist()
        if len(tokens) == 1 and int(tokens[0]) in symbol:
            root_set.add(int(tokens[0]))

    result: list[dict[TokenId, int]] = []
    for body in expr.body_rp_expr:
        counts: dict[TokenId, int] = {}
        pending = [int(token) for token in body.tolist()]
        while pending:
            token = pending.pop()
            counts[token] = counts.get(token, 0) + 1
            if token in symbol:
                pending.extend(symbol[token])
        for root in root_set:
            counts.pop(root, None)
        result.append(counts)
    return result
