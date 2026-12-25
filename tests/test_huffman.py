"""哈夫曼编码器的 pytest 测试用例。

测试原则（按课程要求）：
1. 哈夫曼码字不唯一（左右分支 0/1 可互换、相同概率的合并顺序可不同），
   因此只断言码长、平均码长与编码效率，不断言具体码字。
2. 标准答案来自课件。
3. 空输入与单符号输入的预期结果为本项目自定义约定，理由见对应测试与 README。
"""

import pytest

from huffman import average_length, build_code, decode, efficiency, encode, entropy

# 课件中的概率分布
FREQ = {"A": 0.4, "B": 0.3, "C": 0.15, "D": 0.1, "E": 0.05}
EXPECTED_LENGTHS = {"A": 1, "B": 2, "C": 3, "D": 4, "E": 4}


@pytest.fixture()
def codes():
    return build_code(FREQ)


def _lengths(code_table):
    return {symbol: len(code) for symbol, code in code_table.items()}


# ---------- 课件标准答案：码长、平均码长、效率 ----------

def test_code_lengths_match_textbook(codes):
    """概率 (0.4, 0.3, 0.15, 0.1, 0.05) 的码长应为 1, 2, 3, 4, 4。"""
    assert _lengths(codes) == EXPECTED_LENGTHS


def test_code_lengths_accept_probability_sequence():
    """直接传入概率序列（不写符号名）也应得到同样的码长分布 1, 2, 3, 4, 4。"""
    sequence_codes = build_code([0.4, 0.3, 0.15, 0.1, 0.05])
    assert sorted(len(code) for code in sequence_codes.values()) == [1, 2, 3, 4, 4]


def test_average_length_match_textbook(codes):
    """平均码长 L = 0.4*1 + 0.3*2 + 0.15*3 + 0.1*4 + 0.05*4 = 2.05。"""
    assert average_length(FREQ, codes) == pytest.approx(2.05, abs=1e-9)


def test_efficiency_about_98_percent(codes):
    """H ≈ 2.0087 bit，H / L ≈ 97.99%，即课件给出的约 98.0%。"""
    assert entropy(FREQ) == pytest.approx(2.0087, abs=1e-3)
    assert efficiency(FREQ, codes) * 100 == pytest.approx(98.0, abs=0.1)


# ---------- 结构性质 ----------

def test_codes_are_prefix_free(codes):
    """任一码字都不能是另一码字的前缀，否则解码会有歧义。"""
    items = list(codes.items())
    for i, (symbol_i, code_i) in enumerate(items):
        assert code_i, f"符号 {symbol_i!r} 的码字不应为空"
        for j, (symbol_j, code_j) in enumerate(items):
            if i != j:
                assert not code_j.startswith(code_i), (
                    f"{symbol_j} 的码字 {code_j} 以 {symbol_i} 的码字 {code_i} 为前缀"
                )


# ---------- 编码后再解码必须还原原文 ----------

@pytest.mark.parametrize(
    "text",
    ["A", "ABCDE", "ABACABADABAEACAB", "E" * 50],
    ids=["single-char", "all-symbols", "mixed-text", "repeated-char"],
)
def test_encode_then_decode_restores_text(codes, text):
    bits = encode(text, codes)
    assert set(bits) <= {"0", "1"}
    assert len(bits) == sum(len(codes[ch]) for ch in text)
    assert decode(bits, codes) == text


# ---------- 自定义约定：空输入 ----------

def test_empty_distribution_raises_value_error():
    """空输入（空分布）：没有任何可编码的符号，约定抛 ValueError。

    理由：空分布不存在哈夫曼树；若返回空码表，后续 encode 会静默输出空串，
    把调用方的错误掩盖掉，因此显式报错。
    """
    with pytest.raises(ValueError):
        build_code({})
    with pytest.raises(ValueError):
        build_code([])


def test_empty_text_roundtrip_is_empty_string(codes):
    """空文本不含任何符号：encode 得到 0 比特（空串），decode 还原为空文本。"""
    assert encode("", codes) == ""
    assert decode("", codes) == ""


# ---------- 自定义约定：只有一种符号 ----------

SINGLE = {"A": 1.0}


@pytest.fixture()
def single_codes():
    return build_code(SINGLE)


def test_single_symbol_gets_one_bit_code(single_codes):
    """单符号信源：约定码表只有 A，且码字长为 1。

    理由：单符号信源熵为 0，理论上无需传递信息；但若给空码字，encode 会输出
    空串，解码端无法区分“一段 A”与“空文本”。约定 1 位码字后码字非空、
    编解码可逆，且天然满足前缀码性质。
    """
    assert list(single_codes) == ["A"]
    assert len(single_codes["A"]) == 1
    assert set(single_codes["A"]) <= {"0", "1"}


def test_single_symbol_roundtrip(single_codes):
    """按 1 位码字约定，“AAAA”应编码成 4 位比特串，并可完整还原。"""
    bits = encode("AAAA", single_codes)
    assert len(bits) == 4
    assert decode(bits, single_codes) == "AAAA"


def test_single_symbol_average_length_and_efficiency(single_codes):
    """约定 1 位码字后：平均码长 1.0；熵为 0，因此效率 H / L = 0%。"""
    assert entropy(SINGLE) == pytest.approx(0.0, abs=1e-12)
    assert average_length(SINGLE, single_codes) == pytest.approx(1.0)
    assert efficiency(SINGLE, single_codes) == pytest.approx(0.0, abs=1e-12)
