"""哈夫曼编码核心模块。

约定：符号为字符串；码字为由 ``"0"`` / ``"1"`` 组成的非空字符串。
"""

from __future__ import annotations

import heapq
import math
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path

__all__ = [
    "average_length",
    "build_code",
    "count_frequencies",
    "decode",
    "efficiency",
    "encode",
    "entropy",
    "read_text",
]


def _positive_weights(freq):
    """校验输入，返回 ([(符号, 正权重), ...], 总权重)。

    接受 ``{符号: 权重}`` 映射，或权重序列（此时符号依次为 ``"0"``、``"1"``...）。
    权重为 0 的符号不参与建树，也不会获得码字。
    """
    if isinstance(freq, Mapping):
        items = list(freq.items())
    elif isinstance(freq, Sequence) and not isinstance(freq, (str, bytes, bytearray)):
        items = [(str(index), weight) for index, weight in enumerate(freq)]
    else:
        raise TypeError("freq 应为 {符号: 概率/权重} 映射或权重序列")

    if not items:
        raise ValueError("频率分布不能为空")

    total = 0.0
    positive = []
    for symbol, weight in items:
        if isinstance(weight, bool) or not isinstance(weight, (int, float)):
            raise TypeError(f"符号 {symbol!r} 的权重必须是数值")
        weight = float(weight)
        if not math.isfinite(weight):
            raise ValueError(f"符号 {symbol!r} 的权重必须是有限数")
        if weight < 0:
            raise ValueError(f"符号 {symbol!r} 的权重不能为负数")
        total += weight
        if weight > 0:
            positive.append((symbol, weight))

    if total <= 0:
        raise ValueError("权重之和必须大于 0")
    return positive, total


def build_code(freq):
    """根据符号频率/概率分布构造哈夫曼码表并返回 ``{符号: 码字}``。

    建树过程：每次从最小堆中取出权重最小的两棵树合并，直到只剩一棵。
    叶子节点的深度即对应符号的码长；左边分支记为 ``0``，右边分支记为 ``1``。

    边界约定：
    - 空分布 / 全零 / 含负数：抛 ``ValueError``。
    - 只有一种符号：返回 ``{符号: "0"}``（1 位码字，保证编解码可逆）。
    - 权重为 0 的符号：不分配码字。
    """
    items, _ = _positive_weights(freq)
    if len(items) == 1:
        return {items[0][0]: "0"}

    # 堆元素: (权重, 入堆序号, 节点)；序号唯一，保证相同权重时顺序确定。
    # 节点: ("L", 符号) 为叶子，("N", 左子树, 右子树) 为内部节点。
    heap = []
    order = 0
    for symbol, weight in items:
        heapq.heappush(heap, (weight, order, ("L", symbol)))
        order += 1

    while len(heap) > 1:
        weight_a, _, node_a = heapq.heappop(heap)
        weight_b, _, node_b = heapq.heappop(heap)
        heapq.heappush(heap, (weight_a + weight_b, order, ("N", node_a, node_b)))
        order += 1

    root = heap[0][2]
    codes = {}
    stack = [(root, "")]
    while stack:
        node, prefix = stack.pop()
        if node[0] == "L":
            codes[node[1]] = prefix
        else:
            _, left, right = node
            stack.append((right, prefix + "1"))
            stack.append((left, prefix + "0"))
    return codes


def encode(text, codes):
    """按码表把文本编码为比特串；空文本返回空串。

    遇到码表中不存在的符号时抛 ``ValueError``。
    """
    if not text:
        return ""
    parts = []
    for symbol in text:
        try:
            parts.append(codes[symbol])
        except KeyError:
            raise ValueError(f"符号 {symbol!r} 不在码表中") from None
    return "".join(parts)


def decode(bits, codes):
    """按码表把比特串解码还原为文本；空串返回空串。

    码表是前缀码时逐位累积，匹配到码字就输出对应符号。
    遇到非 ``0``/``1`` 字符、重复码字或无法匹配的尾部时抛 ``ValueError``。
    """
    if not bits:
        return ""
    reverse = {}
    for symbol, code in codes.items():
        if not code:
            raise ValueError(f"符号 {symbol!r} 的码字为空，无法解码")
        if code in reverse:
            raise ValueError(f"码表中存在重复码字 {code!r}，无法唯一解码")
        reverse[code] = symbol

    decoded = []
    buffer = ""
    for bit in bits:
        if bit not in ("0", "1"):
            raise ValueError(f"比特串含非法字符 {bit!r}")
        buffer += bit
        if buffer in reverse:
            decoded.append(reverse[buffer])
            buffer = ""
    if buffer:
        raise ValueError(f"比特串末尾存在无法解码的片段 {buffer!r}")
    return "".join(decoded)


def average_length(freq, codes):
    """计算平均码长 L = sum(p_i * l_i)，权重内部按总和归一化。"""
    items, total = _positive_weights(freq)
    missing = [symbol for symbol, _ in items if symbol not in codes]
    if missing:
        raise ValueError(f"码表缺少符号: {missing!r}")
    return sum(weight * len(codes[symbol]) for symbol, weight in items) / total


def entropy(freq):
    """计算信源熵 H = -sum(p_i * log2(p_i))，单位 bit/符号。"""
    items, total = _positive_weights(freq)
    result = 0.0
    for _, weight in items:
        p = weight / total
        result -= p * math.log2(p)
    return result


def efficiency(freq, codes):
    """计算编码效率 H / L，返回 0~1 的比值（乘 100 为百分数）。"""
    avg = average_length(freq, codes)
    if avg <= 0:
        raise ValueError("平均码长为 0，无法计算编码效率")
    return entropy(freq) / avg


def read_text(path, encoding="utf-8"):
    """从文件读入文本并返回全部内容。

    默认按 UTF-8 解码，读取时把换行符统一为 LF；
    其他编码（如 GBK）可通过 ``encoding`` 参数指定。
    文件不存在时抛 ``FileNotFoundError``，解码失败时抛 ``UnicodeDecodeError``。
    """
    return Path(path).read_text(encoding=encoding)


def count_frequencies(text):
    """统计文本中每个字符出现的次数（频数），返回 ``{字符: 次数}``。

    空文本返回空字典。结果按次数从高到低、次数相同按字符排序，便于查看；
    频数可直接作为权重传给 ``build_code``（内部会按总次数归一化）。
    """
    counts = Counter(text)
    return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))
