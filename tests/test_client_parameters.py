from unittest.mock import MagicMock

import pymysql
import pytest
from clickhouse_connect.driver.binding import bind_query

from clients.clickhouse import ClickHouseClient
from clients.mysql import MySQLClient
from clients.parameters import driver_sql
from models.model import DatasourceConfig, DatasourceType
from services.sql_parser import SqlParser


def test_mysql_pool_options_stay_on_engine():
    client = MySQLClient(DatasourceConfig(options={"pool_size": 3, "max_overflow": 2}))
    try:
        assert client.engine.pool.size() == 3
        # Construct a real PyMySQL connection without opening a socket.
        from sqlalchemy import event

        @event.listens_for(client.engine, "do_connect")
        def defer_connection(dialect, record, args, kwargs):
            pymysql.connect(*args, **kwargs, defer_connect=True)
            raise StopIteration

        with pytest.raises(StopIteration):
            client.engine.raw_connection()
    finally:
        client.close()


@pytest.mark.parametrize("dialect", list(DatasourceType))
def test_rewrite_and_bind(dialect):
    sql = "SELECT '?' AS label, x FROM t WHERE y = ? AND z LIKE 'ab%' AND n = ?"
    parser = SqlParser(sql, dialect).parse(True).rewrite({}).add_limit(50).parse_lineage()
    params = ["abc", 7]
    if dialect == DatasourceType.MYSQL:
        client = MySQLClient(DatasourceConfig())
        client.engine = MagicMock()
        connection = client.engine.connect.return_value.__enter__.return_value
        client.execute(parser.sql, params)
        statement, values = connection.exec_driver_sql.call_args.args
        db = pymysql.connect(defer_connect=True)
        db.server_status = 0
        rendered = db.cursor().mogrify(statement, values)
    else:
        client = ClickHouseClient.__new__(ClickHouseClient)
        client._client = MagicMock()
        client.execute(parser.sql, params)
        call = client._client.query.call_args
        rendered, _ = bind_query(*call.args, **call.kwargs)
    assert rendered == "SELECT '?' AS label, x FROM t WHERE y = 'abc' AND z LIKE 'ab%' AND n = 7 LIMIT 50"


@pytest.mark.parametrize("dialect", list(DatasourceType))
def test_comment_and_parameter_count(dialect):
    sql = "SELECT ? /* ? */"
    assert driver_sql(sql, dialect, 1) == "SELECT %s /* ? */"
    with pytest.raises(ValueError, match="数量"):
        driver_sql(sql, dialect, 2)
