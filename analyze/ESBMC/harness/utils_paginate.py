"""ESBMC-Python 形式化验证入口：分页计算 paginate。

对应 campus_trade/utils.py 中的 paginate，去掉类型注解之外的非必要语法，
附加断言描述分页不变量：最后一页必须可访问，页码必须被限制在合法范围。
"""


def paginate(total: int, page: int, page_size: int) -> tuple[int, int]:
    safe_size = max(1, page_size)
    pages = max(1, (total + safe_size - 1) // safe_size)
    safe_page = min(max(1, page), pages)
    return safe_page, (safe_page - 1) * safe_size


# 不变量 1：total=10, page_size=4 时共有 3 页，请求第 3 页应得到第 3 页和偏移 8
result = paginate(10, 3, 4)
safe_page = result[0]
offset = result[1]
assert safe_page == 3
assert offset == 8

# 不变量 2：页码超过总页数时应被钳制到最后一页
clamped = paginate(9, 99, 4)
assert clamped[0] == 3
assert clamped[1] == 8

# 不变量 3：page_size 非正时按下界 1 处理
fallback = paginate(2, 2, 0)
assert fallback[0] == 2
assert fallback[1] == 1
