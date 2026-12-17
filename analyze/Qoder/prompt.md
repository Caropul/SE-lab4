# 大模型分析记录（Qoder）

- 工具/模型：Qoder（QoderCN AI 编程助手内置大模型）
- 分析对象：CampusTrade 项目核心模块
  - `campus_trade/domain/validators.py`
  - `campus_trade/domain/state_machine.py`
  - `campus_trade/services/access.py`
  - `campus_trade/services/auth_service.py`
  - `campus_trade/services/product_service.py`
  - `campus_trade/data/database.py`
  - `campus_trade/data/user_repository.py`
  - `campus_trade/data/product_repository.py`
  - `campus_trade/utils.py`
- 结果文件：`true_positive.json`、`false_positive.json`

## 使用的 Prompt

```text
你是一名软件安全与代码审查专家。请分析下面来自 Python 项目 CampusTrade 的代码，
找出其中真实存在的缺陷（重点关注：注入类漏洞、密码学/随机数误用、资源泄漏、
空指针/None 解引用、边界与逻辑错误、权限校验缺失）。

要求：
1. 只报告有明确代码证据的缺陷，说明触发条件；
2. 每条缺陷给出 CWE 编号、缺陷名称、文件路径、行号和对应代码；
3. 不确定的疑似缺陷单独列出，标注“待验证”；
4. 输出 JSON 数组，字段为 cwe、name、file、line、at、reason。

待分析文件：
（依次提供 campus_trade/domain/validators.py、domain/state_machine.py、services/access.py、
services/auth_service.py、services/product_service.py、data/database.py、
data/user_repository.py、data/product_repository.py、utils.py 的关键代码）
```

## 模型判断与人工复核说明

- 对 `product_repository._order_clause` 中按校区生成 `CASE WHEN '{campus}' ...`
  的字符串拼接，模型最初标记为“疑似 SQL 注入”。复核后确认 `campus` 与
  `distance_km` 均来自 `config.CAMPUS_INFO` 常量表且经过 `float()` 转换，
  不包含用户输入，判定为误报（见 `false_positive.json`）。
- 注入缺陷之后再次运行同一分析流程，命中 5 条真实缺陷（见 `true_positive.json`）。
- 基线代码中额外发现的问题（未计入 `true_positive.json`，将在修复阶段说明）：
  1. `validators.validate_price` 对 `"nan"`/`float("nan")` 返回 NaN（`nan <= 0` 与
     `nan > MAX_PRICE` 均为 False），绕过正数与上限校验（CWE-20）；
  2. `validate_price(0.001)` 四舍五入后返回 `0.0`，违反“价格必须大于 0”的业务约束；
  3. `auth_service._CODE_PEPPER` 为硬编码 HMAC 密钥（CWE-321/798），
     应改为可配置的密钥来源。
