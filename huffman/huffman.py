"""哈夫曼编码核心模块（接口骨架，实现见后续提交）。

约定：符号为字符串；码字为由 ``"0"`` / ``"1"`` 组成的非空字符串。
"""

from __future__ import annotations


def build_code(freq):
    """根据符号频率/概率分布构造哈夫曼码表并返回 ``{符号: 码字}``。"""
    raise NotImplementedError


def encode(text, codes):
    """按码表把文本编码为比特串；空文本返回空串。"""
    raise NotImplementedError


def decode(bits, codes):
    """按码表把比特串解码还原为文本；空串返回空串。"""
    raise NotImplementedError


def average_length(freq, codes):
    """计算平均码长 L = sum(p_i * l_i)。"""
    raise NotImplementedError


def entropy(freq):
    """计算信源熵 H = -sum(p_i * log2(p_i))，单位 bit/符号。"""
    raise NotImplementedError


def efficiency(freq, codes):
    """计算编码效率 H / L，返回 0~1 的比值。"""
    raise NotImplementedError
