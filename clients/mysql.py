from typing import Any
from urllib.parse import quote_plus

from sqlalchemy import create_engine, Engine, text

from clients.base import DatabaseClient
from clients.parameters import driver_sql
from models.model import DatasourceConfig


class MySQLClient(DatabaseClient):
    def __init__(self, datasource_config: DatasourceConfig) -> None:
        super().__init__(datasource_config)

        self.engine: Engine = create_engine(
            f"mysql+pymysql://{quote_plus(datasource_config.username)}:{quote_plus(datasource_config.password)}"
            f"@{datasource_config.host}:{datasource_config.port}/{datasource_config.database}"
            f"?charset=utf8mb4",
            pool_pre_ping=True,
            pool_size=int(datasource_config.options.get("pool_size", 5)),
            max_overflow=int(datasource_config.options.get("max_overflow", 10)),
            future=True
        )

    def execute(self, sql: str, params: list | None = None) -> tuple[list[str], list[dict[str, Any]]]:
        statement = driver_sql(sql, "mysql", len(params)) if params else sql
        with self.engine.connect() as connection:
            if params:
                result = connection.exec_driver_sql(statement, tuple(params))
            else:
                result = connection.execute(text(statement))
            connection.commit()
            if result.returns_rows:
                columns = list[str](result.keys())
                rows = [dict[Any, Any](row) for row in result.mappings().all()]
                return columns, rows
            return [], []

    def close(self) -> None:
        self.engine.dispose()
