# 校园易物 CampusTrade

> 软件工程实验四：在校园二手交易桌面应用基础上完成软件分析、软件测试与缺陷修复
> Python 3.13 + Tkinter + SQLite，分层架构，158 个自动化测试，`pylint` 10.00/10

校园易物把「发布闲置 → 审核 → 搜索 → 预约 → 线下交易 → 纠纷处理」的完整链路做成了一个
可直接运行的桌面程序。买家、卖家和管理员共用同一入口，权限在后端服务层严格校验；所有关键
操作写入不可篡改的审计日志。

## 快速开始

```bash
# 1. 环境要求：Python 3.11+（本项目在 3.13.7 上开发），Tkinter 随官方 Python 一起安装
python --version

# 2. 启动（首次运行会自动创建数据库并写入演示数据）
python run.py

# 3. 想要一个干净的数据库（只保留管理员账号）
python run.py --empty
```

开发工具（可选）：`pip install -r requirements-dev.txt`。

首次启动会在 `data/campus_trade.db` 创建 SQLite 数据库，并写入演示账号、商品、预约和聊天记录。
开发模式下验证码会直接显示在登录界面，演示账号支持一键登录。

### 演示账号

| 角色 | 手机号 | 说明 |
| --- | --- | --- |
| 卖家 | `13800000001` | 林小满，南京大学仙林校区，已认证 |
| 买家 | `13800000002` | 张三，有预约、收藏和一段私聊 |
| 买家 | `13800000003` | 李四，有一笔已完成的交易 |
| 管理员 | `18800000000` | 平台管理员，可进入管理工作台 |

校园认证演示码：`NJU-XL-2024`（南大仙林）、`NJU-GL-2024`（南大鼓楼）、
`SEU-JLH-2024`（东南九龙湖）等，完整列表见 `campus_trade/config.py`。

## 已实现功能

- **账号与权限**：手机号 + 验证码登录/注册，验证码 HMAC 哈希存储、5 分钟有效期、每分钟限流；
  换绑手机号；校园认证开通卖家权限；封禁后登录和业务操作被拒绝。
- **商品生命周期**：草稿、待审核、已发布、已预订、已下架、违规下架、已售出、交易待处理、回收站；
  状态机集中管理，非法迁移直接报错。已发布商品修改采用「修订版本」：审核期间旧内容继续展示。
- **审核与违规治理**：管理员审核新发布/修改、驳回原因通知卖家、轻微违规下架整改、严重违规永久
  删除并留痕、账号封禁与解封。
- **搜索**：关键词、分类、价格区间、校区、成色组合筛选，最新/价格/距离排序，分页与空状态；
  草稿、待审核、下架、违规、已售出和回收站商品不会出现在结果中。
- **预约与交易**：多买家同时预约、卖家确认一人后自动关闭其他申请、取消后重新开放并邀请原申请者
  重新申请、双方共同确认交易完成、单方确认超时冻结、管理员介入判定。
- **私聊与举报**：商品维度会话、未读计数、下架/售出后只读、每条消息可举报；管理员只有在举报
  流程中才能查看被举报消息，且查看行为写入审计日志。
- **通知中心**：系统通知与私聊分离、未读标识、点击跳转、同一事件去重、用户不可删除。
- **统计看板**：卖家经营数据、买家预约数据、管理员平台数据，数字可点击进入对应列表，严格按角色
  与数据归属隔离。
- **可靠性**：SQLite WAL + `BEGIN IMMEDIATE` + 条件更新 + 部分唯一索引保证预约并发一致性；
  审计表触发器禁止更新/删除；提供数据库在线备份能力。

## 实验四成果

- 实验报告：[实验报告.pdf](实验报告.pdf)（源文件：`docs/实验四报告.html`）
- 软件分析：`analyze/Bandit/`、`analyze/Qoder/`、`analyze/ESBMC/`
- 软件测试：`tests/test_validators_unit.py`、`tests/test_integration_flow.py`、`test/fuzz/`、`test/*.log`
- 持续集成：`.github/workflows/ci.yml`（GitHub Actions 运行测试并统计覆盖率）

## 架构

```
run.py                       桌面入口
campus_trade/
├── domain/                  领域层：枚举、数据类、校验、商品状态机、异常
├── data/                    SQLite schema、连接管理、仓储、演示数据
├── services/                用例层：认证、商品、搜索、预约交易、消息、管理、统计
├── ui/                      Tkinter 桌面客户端（主题、组件、7 个页面）
├── config.py                业务策略与演示数据配置
└── utils.py                 ID、时间、分页、价格格式化
tests/                       158 个 pytest 用例
analyze/                     静态分析、大模型分析与形式化验证证据
test/                        测试日志、模糊测试 harness、语料与崩溃复现证据
docs/                        实验四报告源文件与 CI 成功截图
```

调用方向严格单向：`ui → services → data → SQLite`，`domain` 被各层共享且不依赖框架。
每个服务方法自己开启事务、刷新当前用户并做权限检查；GUI 只负责展示和收集输入。

## 测试与代码风格

```bash
# 全量单元/集成测试（无需启动 GUI）
python -m pytest

# 核心校验器单元测试与语句/分支覆盖率
python -m pytest tests/test_validators_unit.py \
  --cov=campus_trade.domain.validators --cov-branch --cov-report=term-missing

# 代码风格检查
python -m pylint campus_trade run.py --rcfile=pylintrc
```

当前结果：

- `158 passed`（原有 114 个测试 + 新增 42 个校验器单元测试 + 2 个跨模块集成测试）
- 核心校验器 `campus_trade/domain/validators.py` 语句与分支覆盖率均为 100%
- `pylint`：**10.00/10**
- GitHub Actions CI：测试与覆盖率流水线通过

`pylintrc` 中仅关闭了与分层/桌面 UI 写法相关的复杂度规则（如 `too-many-instance-attributes`、
`attribute-defined-outside-init`），理由写在配置文件注释里；`E`/`W`/`C` 类问题均已修复。

## 设计取舍

- **已发布商品修改不直接下架**：引入 `product_revisions`，审核期间线上继续展示旧版本，审核通过后
  原子替换，避免买家看到半成品或商品凭空消失。卖家端显示为「修改待审核」。
- **并发确认**：先 `BEGIN IMMEDIATE`，再用 `UPDATE ... WHERE status = 'published'` 的条件更新抢占，
  最后由部分唯一索引 `WHERE status='confirmed'` 兜底；10 线程测试只有 1 个成功。
- **审计不可篡改**：审计表使用 SQLite 触发器拒绝 `UPDATE`/`DELETE`，服务层只提供追加接口。
- **管理员看私聊**：普通入口拿不到会话；只能通过举报详情调用 `view_reported_chat`，该调用强制写入
  `view_private_chat` 审计记录。
- **超时冻结**：管理员在工作台点击「检查超时交易并冻结」触发扫描，默认 72 小时；生产环境可改为
  定时任务，核心状态机与通知逻辑已经具备。

## Git 与远程仓库

远程仓库：<https://github.com/Caropul/SE-lab4.git>  
提交记录按「分析证据 → 测试与模糊测试 → CI → 缺陷修复 → 报告」拆分，便于回溯每一步工作。

## 参考文献

1. PEP 8 – Style Guide for Python Code. <https://peps.python.org/pep-0008/>
2. Google Python Style Guide. <https://google.github.io/styleguide/pyguide.html>
3. Pylint documentation. <https://pylint.readthedocs.io/>
4. pytest documentation. <https://docs.pytest.org/>
5. SQLite: Write-Ahead Logging. <https://www.sqlite.org/wal.html>
6. SQLite: Partial Indexes. <https://www.sqlite.org/partialindex.html>
7. ISO/IEC 25010:2011 Systems and software Quality Requirements and Evaluation.
