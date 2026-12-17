# 模糊测试记录（Atheris）

测试对象为项目中的两个纯函数，直接导入真实源码，不使用 mock：

- `test/fuzz/fuzz_paginate.py` → `campus_trade.utils.paginate`
- `test/fuzz/fuzz_price.py` → `campus_trade.domain.validators.validate_price`

## 运行环境

- WSL Ubuntu（Python 3.14.4）+ Atheris 3.1.0（基于 libFuzzer）

## 运行命令

```bash
# 分页不变量
python3 test/fuzz/fuzz_paginate.py test/fuzz/corpus/paginate \
  -max_total_time=20 -artifact_prefix=test/fuzz/crashes/paginate/

# 价格不变量（附带字典引导 NaN/Inf/0.001）
python3 test/fuzz/fuzz_price.py test/fuzz/corpus/price \
  -dict=test/fuzz/price.dict -max_total_time=30 \
  -artifact_prefix=test/fuzz/crashes/price/
```

## 发现并保留的崩溃输入

### 1. paginate 末页不可达（CWE-193 差一错误）

- 崩溃文件：`test/fuzz/crashes/paginate/crash-ac3a2ffeea51a71c538e177fc729d35e90775fdb`
- 原始字节：`64646464 0a000022 5400 00`（11 字节）
- 解析参数（`ConsumeInt(4)`、`ConsumeInt(4)`、`ConsumeInt(2)` 小端）：
  `total=1684300900, page=570425354, page_size=84`
- 实际结果：`paginate` 返回 `safe_page=20051201`，
  而真实总页数 `ceil(total / page_size)=20051202`，末页永远无法翻到。
- 日志：`test/fuzz/crashes/paginate/atheris_paginate.log`（发现过程）、
  `test/fuzz/crashes/paginate/reproduce.log`（复现过程）

复现命令：

```bash
python3 test/fuzz/fuzz_paginate.py \
  test/fuzz/crashes/paginate/crash-ac3a2ffeea51a71c538e177fc729d35e90775fdb
```

### 2. validate_price 接受 NaN（CWE-20 输入校验不当）

- 崩溃文件：`test/fuzz/crashes/price/crash-b1b76984801f55d156fd6e34fef0860ce2028701`
- 原始字节：`2b 4e 61 4e`，即字符串 `+NaN`
- 实际结果：`validate_price("+NaN")` 返回 `nan`，逃过
  `value <= 0` 与 `value > MAX_PRICE` 检查。
- 日志：`test/fuzz/crashes/price/atheris_price.log`（发现过程）、
  `test/fuzz/crashes/price/reproduce.log`（复现过程）

复现命令：

```bash
python3 test/fuzz/fuzz_price.py \
  test/fuzz/crashes/price/crash-b1b76984801f55d156fd6e34fef0860ce2028701
```

## 字典与初始语料

- `test/fuzz/price.dict`：libFuzzer 字典（需带引号），引导 `nan/NaN/inf/-inf/0.001`
- `test/fuzz/corpus/price/seed1`：合法/非法价格初始种子
- `test/fuzz/corpus/paginate/seed1`：`(total=10, page=1, page_size=3)` 初始种子
