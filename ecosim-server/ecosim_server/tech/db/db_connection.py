from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, ClassVar

from ecosim_common.tech.logger.logger import ESPLogger
from ecosim_server.config.server_config import DatabaseConfig
from ecosim_server.tech.db.db_types import DTO, GenericEntity, GenericId
from psycopg import sql
from sqlalchemy import Column, Engine, create_engine, inspect
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session


@dataclass
class DBConnection:
    _logger: ClassVar[ESPLogger] = ESPLogger("DBConnection")

    _base_model: Any = field()
    _db_engine: Engine = field()
    default_schema: str = field()

    @staticmethod
    def of_db_config_and_model(
        db_config: DatabaseConfig,
        base_model: Any,
    ) -> DBConnection:
        return DBConnection(
            _base_model=base_model,
            _db_engine=DBConnection.engine_of(db_config),
            default_schema=db_config.schema,
        )

    @staticmethod
    def engine_of(db_config: DatabaseConfig) -> Engine:
        return create_engine(db_config.generate_sqlalchemy_db_url()).execution_options(schema_translate_map={None: db_config.schema})

    def __post_init__(self) -> None:
        self._base_model.metadata.create_all(self._db_engine)

    def create_measurement_table(
        self,
        table: type[GenericEntity],
    ) -> None:
        table_name = table.__tablename__  # type: ignore # __tablename__ is part of SQLAlchemy
        if self.table_exists(table_name):
            DBConnection._logger.debug("Table %s already exists -> skipping creation", table_name)
            return
        DBConnection._logger.debug("Creating table %s", table_name)
        table.__table__.create(self._db_engine)  # type: ignore # __table__ is part of SQLAlchemy

    def add_column(
        self,
        table: type[GenericEntity],
        column: Column[Any],
    ) -> None:
        """Adds the column to the class and, unless it is there already, to the table in the database."""
        table_name = table.__tablename__  # type: ignore # __tablename__ is part of SQLAlchemy
        statement = sql.SQL("ALTER TABLE {} ADD COLUMN IF NOT EXISTS {} {}").format(
            sql.Identifier(self.default_schema, table_name),
            sql.Identifier(column.name),
            sql.SQL(column.type.compile(dialect=self._db_engine.dialect)),
        )
        DBConnection._logger.debug("Adding column %s to table %s", column.name, table_name)
        with self._db_engine.begin() as connection:
            connection.exec_driver_sql(statement.as_string(), execution_options={"no_parameters": True})
        setattr(table, column.name, column)

    def column_names(
        self,
        table_name: str,
    ) -> list[str]:
        """The names of the columns of the table, none if it does not exist."""
        if not self.table_exists(table_name):
            return []
        return [column["name"] for column in inspect(self._db_engine).get_columns(table_name=table_name, schema=self.default_schema)]

    def table_exists(
        self,
        table_name: str,
    ) -> bool:
        try:
            inspector = inspect(self._db_engine)
            return inspector.has_table(table_name=table_name, schema=self.default_schema)
        except OperationalError as e:
            DBConnection._logger.error("An error occurred while checking if table exists: %s", e)
            return False

    def insert_into(
        self,
        param: DTO[GenericId],
    ) -> GenericId:
        with Session(self._db_engine) as session:
            session.add(param)
            session.commit()
            return param.id()

    def upsert(
        self,
        param: DTO[GenericId],
    ) -> GenericId:
        with Session(self._db_engine) as session:
            session.merge(param)
            session.commit()
            return param.id()

    def select_by_id(
        self,
        table: type[GenericEntity],
        entity_id: GenericId,
    ) -> DTO[GenericId] | None:
        with Session(self._db_engine) as session:
            return session.query(table).filter_by(**{table.id_column().name: entity_id}).first()

    def update(
        self,
        param: DTO[GenericId],
    ) -> None:
        table = param.__class__
        with Session(self._db_engine) as session:
            current = session.query(table).filter_by(**{table.id_column().name: param.id()}).first()
            for key, value in param.__dict__.items():
                if key != table.id_column().name and not key.startswith("_sa_"):
                    setattr(current, key, value)
            session.commit()

    def session(self) -> Session:
        return Session(self._db_engine)
