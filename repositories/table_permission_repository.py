from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from repositories.entities import TablePermissionEntity, TableEntity


class TablePermissionRepository:
    def __init__(self, session: Session):
        self._session = session

    def find_unauthorized_tables(self, dept_id: str, user_code: str, table_names: list[str], datasource_id: str) -> list[str]:
        if not table_names:
            return []

        requested = set(table_names)
        permission = TablePermissionEntity
        authorized_ids = select(permission.table_id).where(
            permission.datasource_id == datasource_id,
            or_(
                and_(permission.principal_type == "user", permission.principal_id == user_code),
                and_(permission.principal_type == "dept", permission.principal_id == dept_id),
            ),
        )
        authorized_names = select(TableEntity.table_name).where(
            TableEntity.datasource_id == datasource_id,
            TableEntity.table_name.in_(requested),
            TableEntity.id.in_(authorized_ids),
        )
        return sorted(requested.difference(self._session.scalars(authorized_names)))
