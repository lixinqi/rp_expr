# `get_unique_symbols_in_lets.viba`

`get_unique_symbols_in_lets(expr)` 返回 `list[dict[TokenId, int]]`，每段输入序列对应一个 TokenId 计数字典，列表顺序与 `expr.body_rp_expr` 一致。字典的 keys 是该序列的非 root 可达 TokenId，values 是对应 TokenId 在该序列展开树中的出现次数。

`dict.keys()` 本身支持集合运算，因此同一份返回值同时提供去重后的集合视图和逐序列计数，无需另行返回 set，也不再把多段序列的计数合并成一个 dict。

## 字典 keys 的构造

`symbol_token_ids` 与 `symbol_token_tensors` 按下标构成 symbol 绑定：每个 symbol TokenId 对应一个有序 child TokenId 数组。

对每个 body 的 TokenId 递归展开并计数。所有「body 只有一个 TokenId 且该 TokenId 在 symbol 表中」的 TokenId 构成 `root_set`；计数完成后，从每个字典中移除整个 `root_set`。

字典的 keys 与原先返回的集合保持同一语义：该 body 的所有可达 TokenId，减去所有序列 root。单 primitive body 不会被当成 root 删除，空 body 对应空字典。

symbol TokenId 绑定有序 child 序列，字典的键因此既可能是 primitive，也可能是编码有序子表达式的 symbol。

## 出现次数的口径

计数按 body 分别进行，不跨序列累加。每访问一次 TokenId，计数加一；遇到 symbol 时继续访问它的 children，重复引用同一 symbol 时，其全部 children 也重复计数。



* primitive TokenId 的计数等于该 primitive 在这一段原始序列中的出现次数。

* symbol TokenId 的计数是该 symbol 在这一段折叠表达式展开树中的出现次数，不是在原始序列上重新搜索其 primitive pattern 的全部匹配次数。

* root 不出现在返回字典中，但 root 的 children 仍参与计数。

计数总和包含未排除的中间 symbol 节点，因此不能作为原始序列长度。单纯提取集合时使用 `.keys()`；读取某个 TokenId 的次数时使用 `counts[token_id]`。

## 用法：同一字典提供 keys 与 counts



```
from rp_expr import RpExprParser, get_unique_symbols_in_lets

expr, _ = RpExprParser(window_size=8, fold_policy="default")([
    [0, 1] * 5,
    [0, 1] * 4,
])
```



```
# counts: list[dict[int, int]]，按输入顺序排列的非 root TokenId 计数字典
counts = get_unique_symbols_in_lets(expr)
[dict(sorted(c.items())) for c in counts]
# Out: [{0: 5, 1: 5, 2: 1, 3: 2}, {0: 4, 1: 4, 2: 1, 3: 1}]

# keys 直接支持集合运算，无需另外返回 set
counts[0].keys() ^ counts[1].keys()
# Out: set()

# 两段序列各自的次数仍可分别读取
counts[0][0], counts[1][0]
# Out: (5, 4)
```

上例中的 root 为 `4`、`5`，已从两个字典中排除。primitive `0`、`1` 在两段序列中分别出现 5 次和 4 次；中间 symbol `2` 分别出现一次，symbol `3` 分别出现两次和一次。两个字典的 keys 相同，values 不同。

两段空序列返回 `[{}, {}]`；两段相同的单 primitive 序列 `[[0], [0]]` 返回 `[{0: 1}, {0: 1}]`；一侧为空的 `[[], [0]]` 返回 `[{}, {0: 1}]`。

## 关联测试



| 测试                                                                    | 覆盖内容                                |
| --------------------------------------------------------------------- | ----------------------------------- |
| `test_returned_dict_keys_match_previous_sets`                         | 每段一个字典，keys 与原非 root 可达集合一致         |
| `test_occurrences_are_counted_per_sequence`                           | 同一 primitive 在两段序列中分别计数，keys 支持集合运算 |
| `test_counts_follow_nested_symbol_references`                         | 多层 symbol 和重复 child 引用按展开次数累加       |
| `test_all_roots_are_excluded_but_descendants_still_count`             | 排除全部 root，仍展开其 children             |
| `test_empty_sequences`、`test_one_empty_sequence`                      | 空 body 对应空字典                        |
| `test_single_primitive_counts_are_separate`                           | 单 primitive 不被误删，不跨序列合计             |
| `test_unfolded_body_counts_repeated_primitives`                       | 无 symbol 的 body 也能按次数计数             |
| `test_multiple_sequences_preserve_input_order`、`test_no_input_bodies` | 多段顺序与无 body 的空列表                    |

## 附录：Viba 类型定义

### `get_unique_symbols_in_lets`



```
get_unique_symbols_in_lets =
     SymbolCounts
  <- $expr LetsListTokenRpExpr { 联合解析得到的有序 symbol DAG }
```

### `SymbolCounts`

返回类型独立定义，直接对应 Python 的 `list[dict[TokenId, int]]`。



```
SymbolCounts =
    list[dict[TokenId, int { 在这一段 body 展开树中的出现次数 }]] {
      按输入顺序排列的计数字典，每个字典的 keys 为非 root 可达 TokenId
    }
```

### `LetsListTokenRpExpr`

保留源码实际的一维 NumPy 数组类型，而不是改写成 Python list。



```
LetsListTokenRpExpr =
    Object                                                        { 联合折叠后的有序 symbol DAG }
  * $symbol_token_ids list[TokenId]                    { 折叠产生的 symbol TokenId }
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