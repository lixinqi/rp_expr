# `get_unique_symbols_in_lets.viba`

`get_unique_symbols_in_lets(expr)` 把 `RpExprParser` 产出的 `LetsListTokenRpExpr` 读成两份表达同一结构的信息：每段输入序列的有序 motif token 集合，以及每个 TokenId 在展开后的序列里出现多少次。前者用于比较两段序列的结构差异，后者用于回补集合本身丢掉的重复次数。

## 集合的构造

对 `expr.body_rp_expr` 中每个 body 分别取值：



* body 只有一个 TokenId，且该 TokenId 在 `symbol_token_ids` 中时，取 `reachable_symbols(expr, token)`。这类 body 是整段序列折叠后的 root。

* 其余情况逐个 TokenId 取 `reachable_symbols` 再取并集。

最后统一减去 `root_set`。`root_set` 收集所有「body 只有一个 symbol TokenId」的 root，减掉后集合里只剩各段序列内部共享的 motif token，不含各段序列自身的整体标识，两段序列才可以元素对元素地比较。

`reachable_symbols` 沿 `symbol_token_tensors` 遍历有序 DAG，所以集合中的 symbol TokenId 编码的是有序子表达式：相同顺序的 motif 得到同一个 TokenId，顺序不同得到不同 TokenId。

## 出现次数的口径

`occurrences` 统计全部 body 递归展开后的 TokenId 计数：把每个 body 的 TokenId 入栈，遇到 symbol TokenId 时把它的 child 序列继续入栈，每次弹出计数加一。

由此得到两个直接可用的结论：



* symbol TokenId 的出现次数等于该 motif 在展开序列中出现的次数，包含它被其它 symbol 引用的情况。

* primitive TokenId 的出现次数等于该 primitive 在原始序列中的出现次数。

计数包含 symbol TokenId 自身，因此 `sum(occurrences.values())` 大于原始序列长度，两者不可互相替代。

## 用法：把两段序列的差异转为集合之间的差异

联合解析两段序列后，共享的有序 motif 在两段序列中得到同一个 symbol TokenId。于是「两段序列结构是否一致」转为「两个集合是否一致」：对称差为空说明两段序列由同一组有序 motif 构成，对称差非空则正好给出只在一侧出现的 motif。



```
from rp_expr import RpExprParser, get_unique_symbols_in_lets

expr, _ = RpExprParser(window_size=8, fold_policy="default")([
    [0, 1] * 5,
    [0, 1] * 4,
])
```



```
# token_id_sets: list[set[int]]，每段序列一个集合
# occurrences: dict[int, int]，TokenId 到展开后出现次数
token_id_sets, occurrences = get_unique_symbols_in_lets(expr)
token_id_sets
# Out: [{0, 1, 2, 3}, {0, 1, 2, 3}]

token_id_sets[0] ^ token_id_sets[1]
# Out: set()

dict(sorted(occurrences.items()))
# Out: {0: 9, 1: 9, 2: 2, 3: 3, 4: 1, 5: 1}
```

上例中两段序列只差一次 `[0, 1]` 重复，折叠后共享同一组 motif token，对称差为空；`occurrences` 里 `2` 与 `3` 表示两个中间 motif 分别出现 2 次与 3 次，`4`、`5` 是两段序列各自的 root，各出现一次。重复次数差异保留在 `occurrences` 中，没有进入集合。

## 与结构性差异分的关系

`get_deduped_structural_diff` 直接用第一个元素：取两段序列集合的对称差除以并集，得到 `[0, 1]` 之间的粗粒度结构差异分。`occurrences` 不参与该分数，作为独立的重复次数信息来源供调用方使用。

## 关联测试



| 测试                                                 | 覆盖内容                              |
| -------------------------------------------------- | --------------------------------- |
| `test_returned_sets_and_occurrences`               | 两个返回值都存在，集合长度与 body 数一致，集合不含 root |
| `test_occurrences_count_expanded_token_stream`     | primitive 计数等于原始出现次数，root 计数为 1   |
| `test_occurrences_keys_cover_all_sequence_symbols` | 所有集合元素都出现在 `occurrences` 的键中      |

## 附录：Viba 类型定义

函数用指数类型声明：返回类型在前，带 tag 的输入参数通过 `<-` 连接。返回值保留 Python 二元 tuple 的位置结构。

### `get_unique_symbols_in_lets`



```
get_unique_symbols_in_lets =
     SetsAndCounts
  <- $expr LetsListTokenRpExpr { 联合解析得到的有序 symbol DAG }
```

### `SetsAndCounts`



```
SetsAndCounts =
  (
       list[set[TokenId]] { 按输入顺序排列的非 root 可达 TokenId 集合 },
       dict[TokenId, int { 所有输入 body 中累计的展开出现次数 }]
  )
```

输入类型保留源码实际的 NumPy 数组，而不是替换成 Python list；数组是一维 `np.int64` TokenId 序列。

### `LetsListTokenRpExpr`



```
LetsListTokenRpExpr =
    Object                                          { 联合折叠后的有序 symbol DAG }
  * $symbol_token_ids list[TokenId]      { 折叠产生的 symbol TokenId }
  * $symbol_token_tensors list[np.ndarray["N", np.int64]]  {
      与 symbol_token_ids 按下标对应的有序 child TokenId 数组
    }
  * $body_rp_expr list[np.ndarray["N", np.int64]]          {
      按输入顺序排列的 body TokenId 数组
    }
```

### `TokenId`



```
TokenId = int
```

`occurrences` 是所有输入序列的合计，不区分来自哪段序列，不能直接用于比较两段序列各自的频次。这里的 symbol 次数是该 symbol 在折叠表达式递归展开树中的出现次数，不是在原始序列中搜索其 primitive pattern 所得到的全部匹配次数。

两段空序列返回 `([set(), set()], {})`。没有 symbol 的单 token 序列仍保留该 primitive，且其计数为实际出现次数。计数总和在存在可达 symbol 时大于原始总长度；没有 symbol 时等于原始总长度。