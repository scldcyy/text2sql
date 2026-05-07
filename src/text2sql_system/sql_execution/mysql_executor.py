from __future__ import annotations

import os
import time
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

from text2sql_system.sql_generation.validator import SqlValidator


@dataclass(frozen=True)
class MySqlConfig:
    host: str = "127.0.0.1"
    port: int = 3306
    user: str = "root"
    password: str = ""
    database: str = "sales_dw"
    charset: str = "utf8mb4"
    connect_timeout_seconds: int = 5
    read_timeout_seconds: int = 30
    max_execution_time_ms: int = 5000

    @classmethod
    def from_file(cls, path: str | Path) -> "MySqlConfig":
        config_path = Path(path)
        data = json.loads(config_path.read_text(encoding="utf-8"))
        return cls(
            host=data.get("host", cls.host),
            port=int(data.get("port", cls.port)),
            user=data.get("user", cls.user),
            password=data.get("password", cls.password),
            database=data.get("database", cls.database),
            charset=data.get("charset", cls.charset),
            connect_timeout_seconds=int(data.get("connect_timeout_seconds", cls.connect_timeout_seconds)),
            read_timeout_seconds=int(data.get("read_timeout_seconds", cls.read_timeout_seconds)),
            max_execution_time_ms=int(data.get("max_execution_time_ms", cls.max_execution_time_ms)),
        )

    @classmethod
    def from_file_or_env(cls, path: str | Path) -> "MySqlConfig":
        config_path = Path(path)
        if config_path.exists():
            base = cls.from_file(config_path)
        else:
            base = cls()
        return base.with_env_overrides()

    @classmethod
    def from_env(cls) -> "MySqlConfig":
        return cls().with_env_overrides()

    def with_env_overrides(self) -> "MySqlConfig":
        return MySqlConfig(
            host=os.getenv("MYSQL_HOST", self.host),
            port=int(os.getenv("MYSQL_PORT", str(self.port))),
            user=os.getenv("MYSQL_USER", self.user),
            password=os.getenv("MYSQL_PASSWORD", self.password),
            database=os.getenv("MYSQL_DATABASE", self.database),
            charset=os.getenv("MYSQL_CHARSET", self.charset),
            connect_timeout_seconds=int(os.getenv("MYSQL_CONNECT_TIMEOUT_SECONDS", str(self.connect_timeout_seconds))),
            read_timeout_seconds=int(os.getenv("MYSQL_READ_TIMEOUT_SECONDS", str(self.read_timeout_seconds))),
            max_execution_time_ms=int(os.getenv("MYSQL_MAX_EXECUTION_TIME_MS", str(self.max_execution_time_ms))),
        )


@dataclass(frozen=True)
class ExecutionResult:
    success: bool
    latency_ms: int
    row_count: int = 0
    rows: tuple[dict[str, Any], ...] = ()
    error: str | None = None


class MySqlExecutor:
    def __init__(self, config: MySqlConfig, validator: SqlValidator, preview_rows: int = 20) -> None:
        self.config = config
        self.validator = validator
        self.preview_rows = preview_rows

    def execute(self, sql: str) -> ExecutionResult:
        validation = self.validator.validate(sql)
        if not validation.valid:
            return ExecutionResult(
                success=False,
                latency_ms=0,
                error="; ".join(validation.errors),
            )
        if self._looks_like_multi_statement(sql):
            return ExecutionResult(
                success=False,
                latency_ms=0,
                error="Only one SELECT statement is allowed",
            )

        start = time.perf_counter()
        try:
            pymysql = self._import_pymysql()
            connection = pymysql.connect(
                host=self.config.host,
                port=self.config.port,
                user=self.config.user,
                password=self.config.password,
                database=self.config.database,
                charset=self.config.charset,
                autocommit=True,
                connect_timeout=self.config.connect_timeout_seconds,
                read_timeout=self.config.read_timeout_seconds,
                write_timeout=self.config.read_timeout_seconds,
                cursorclass=pymysql.cursors.DictCursor,
            )
            try:
                with connection.cursor() as cursor:
                    self._set_query_timeout(cursor)
                    cursor.execute(sql)
                    rows = tuple(cursor.fetchmany(self.preview_rows))
                    row_count = cursor.rowcount if cursor.rowcount >= 0 else len(rows)
            finally:
                connection.close()
        except Exception as exc:  # Database drivers expose several vendor-specific exception classes.
            return ExecutionResult(
                success=False,
                latency_ms=self._elapsed_ms(start),
                error=f"{type(exc).__name__}: {exc}",
            )

        return ExecutionResult(
            success=True,
            latency_ms=self._elapsed_ms(start),
            row_count=row_count,
            rows=rows,
        )

    def _set_query_timeout(self, cursor: Any) -> None:
        try:
            cursor.execute("SET SESSION MAX_EXECUTION_TIME = %s", (self.config.max_execution_time_ms,))
        except Exception:
            # Some MySQL-compatible databases do not expose this variable.
            pass

    def _looks_like_multi_statement(self, sql: str) -> bool:
        stripped = sql.strip()
        if stripped.endswith(";"):
            stripped = stripped[:-1]
        return ";" in stripped

    def _elapsed_ms(self, start: float) -> int:
        return int((time.perf_counter() - start) * 1000)

    def _import_pymysql(self) -> Any:
        try:
            import pymysql
        except ImportError as exc:
            raise RuntimeError(
                "PyMySQL is not installed. Install it with `uv sync --extra mysql` "
                "or run commands with `uv run --extra mysql ...`."
            ) from exc
        return pymysql
