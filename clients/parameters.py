from sqlglot import Dialect
from sqlglot.tokens import TokenType


def driver_sql(sql: str, dialect: str, param_count: int) -> str:
    """仅对带参数的 SQL 使用。两个驱动都用 %s 绑定位置参数。"""
    parts = []
    start = 0
    for token in Dialect.get_or_raise(dialect).tokenize(sql):
        if token.token_type == TokenType.PLACEHOLDER and token.text == "?":
            # 原文中的百分号（如 LIKE 和取模）不能参与驱动的格式化。
            parts.append(sql[start:token.start].replace("%", "%%"))
            start = token.end + 1
    if len(parts) != param_count:
        raise ValueError(f"SQL 占位符数量 {len(parts)} 与参数数量 {param_count} 不一致")
    parts.append(sql[start:].replace("%", "%%"))
    return "%s".join(parts)
