# info-theory-toolbox

信息论与编码课程实践项目。第 5 周的主题是**应用开发（一）：哈夫曼编码器**——把代码写成模块，用 pytest 自动化测试检验它，并用 Git 管理，从“脚本”走向“可复现的科研代码”。

## 目录结构

```
info-theory-toolbox/
├── docs/                     # 前几周课程资料（第 2–4 周任务单与第三、四周报告）
├── huffman/
│   ├── __init__.py           # 包导出：build_code / encode / decode / ...
│   └── huffman.py            # 哈夫曼编码核心模块
├── tests/
│   └── test_huffman.py       # pytest 测试用例
├── .gitignore
├── pyproject.toml            # 项目元数据与 pytest 配置（testpaths、pythonpath）
└── README.md
```

## 环境要求

- Python >= 3.10（开发与验证环境：Python 3.12）
- pytest（`pip install pytest`）

## 运行测试

在仓库根目录执行：

```bash
pytest
```

`pyproject.toml` 已配置 `testpaths = ["tests"]` 与 `pythonpath = ["."]`，因此无需安装包，也无需手动设置 `PYTHONPATH`。

## 使用示例

```python
from huffman import average_length, build_code, decode, efficiency, encode

# 课件中的概率分布
freq = {"A": 0.4, "B": 0.3, "C": 0.15, "D": 0.1, "E": 0.05}

codes = build_code(freq)
print(codes)
# 示例输出：{'A': '0', 'B': '10', 'C': '110', 'E': '1110', 'D': '1111'}
# 具体码字不唯一（例如 D 与 E 的码字可互换），但码长一定是 1, 2, 3, 4, 4

print([len(codes[s]) for s in "ABCDE"])          # [1, 2, 3, 4, 4]  码长
print(average_length(freq, codes))               # 2.05             平均码长
print(f"{efficiency(freq, codes) * 100:.1f}%")   # 98.0%            编码效率 H / L

bits = encode("ABACABADABAE", codes)
assert decode(bits, codes) == "ABACABADABAE"     # 编码后再解码必须还原原文
```

> **关于码字不唯一**：哈夫曼码的左右分支可以交换 0/1，相同概率的合并顺序也可以不同，所以具体码字不是唯一的。但码长、平均码长和编码效率是确定的。因此测试**只判断码长、平均码长与效率，不断言具体码字**。

## 接口说明

| 函数 | 说明 |
| --- | --- |
| `build_code(freq)` | 构造哈夫曼码表，返回 `{符号: 码字}`。`freq` 可为 `{符号: 概率或权重}` 映射，也可为权重序列（此时符号依次为 `"0"`, `"1"`, ...）。 |
| `encode(text, codes)` | 按码表把文本编码为 `"0"/"1"` 比特串；空文本返回 `""`；遇到码表中没有的符号抛 `ValueError`。 |
| `decode(bits, codes)` | 按码表把比特串解码还原为文本；空串返回 `""`；非法比特或无法匹配的尾部抛 `ValueError`。 |
| `average_length(freq, codes)` | 计算平均码长 $L = \sum_i p_i l_i$（与 `freq` 使用同一套权重，内部按总权重归一化）。 |
| `entropy(freq)` | 计算信源熵 $H = -\sum_i p_i \log_2 p_i$（bit/符号）。 |
| `efficiency(freq, codes)` | 计算编码效率 $H / L$，返回 0～1 之间的比值（乘 100 即百分数）。 |

## 设计约定（边界情况）

| 情况 | 约定 | 理由 |
| --- | --- | --- |
| 空分布 `build_code({})` / `build_code([])` | 抛 `ValueError` | 没有任何可编码的符号，哈夫曼树不存在；显式报错比返回空码表更安全，避免后续 `encode` 静默输出空串、掩盖调用错误。 |
| 空文本 `encode("", codes)` / `decode("", codes)` | 返回 `""` | 空文本不含任何符号，对应 0 比特；0 比特自然解码为空文本，往返一致。 |
| 只有一种符号（如 `{"A": 1.0}`） | 码表为 `{"A": "0"}`，即 1 位码字 | 单符号信源熵为 0，理论上不需要传递信息；但若给空码字，`encode` 会输出空串，解码端无法区分“一段 A”与“空文本”。约定 1 位码字后码字非空、编解码可逆、天然满足前缀码性质。此时平均码长 1.0，效率 $H/L = 0\%$，这是该约定的已知代价。 |
| 权重为 0 的符号 | 不分配码字 | 该符号不会出现，不参与建树；若把 0 权重符号并入树中只会白白增加其他符号的码长。 |
| 负数、非有限值、总权重为 0 | 抛 `ValueError` / `TypeError` | 不是合法的概率或频率分布。 |
| 概率之和不为 1 | 按总权重归一化后计算 | 输入也可以是频数（如字符出现次数），与概率分布等价。 |
| 相同概率的合并顺序 | 用插入顺序计数保证结果确定 | 同一输入每次运行得到相同码表，便于复现与调试；但不同实现之间码字仍可能不同。 |

## 测试用例（标准答案来自课件）

| 用例 | 预期 | 说明 |
| --- | --- | --- |
| 概率 `(0.4, 0.3, 0.15, 0.1, 0.05)` 的码长 | `A:1, B:2, C:3, D:4, E:4` | 只判断码长，不判断具体码字 |
| 平均码长 | `2.05` | $0.4\times1+0.3\times2+0.15\times3+0.1\times4+0.05\times4$ |
| 编码效率 | 约 `98.0%` | $H \approx 2.0087$ bit，$H/2.05 \approx 0.9799$ |
| 编码 → 解码 | 还原原文 | 含全部 5 个符号的文本往返一致 |
| 前缀码性质 | 任一码字都不是另一码字的前缀 | 保证解码无歧义 |
| 空输入 | 空分布抛 `ValueError`；空文本编解码均为 `""` | 见上方设计约定 |
| 只有一种符号 | 码长 1，平均码长 1.0，效率 0%，往返可还原 | 见上方设计约定 |

权重序列 `[0.4, 0.3, 0.15, 0.1, 0.05]` 与课件中的概率分布等价，同样有一组测试覆盖。

## 开发过程（测试先行）

本项目按“先写测试、再写实现”的 TDD 方式逐步提交：

1. `初始化`：导入前几周课程文档（`docs/`）。
2. `docs`：设计目录结构，编写 README 与 pytest 配置。
3. `test`：先写 `tests/test_huffman.py` 与模块接口骨架（此时测试应为失败/红灯）。
4. `feat`：实现 `build_code` 建树与码长相关函数。
5. `feat`：实现 `encode` / `decode`，全部测试转绿。

## 前几周资料

`docs/` 下保留了第 2–4 周的任务单与报告（熵的可视化、信道容量交互界面、Kaggle 与互信息特征选择），后续周次的代码也可继续按周文件夹（如 `week2_entropy/`、`week3_capacity/`、`week4_kaggle/`）并入本仓库。
