"""Проверка пути и запись результата без частично обновлённых файлов."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import IO


def check_output_path(source: Path, destination: Path) -> None:
    """Отклонить вывод по тому же пути, что и входной файл."""
    if source.resolve() == destination.resolve():
        raise ValueError("входной и выходной файлы должны различаться")


@contextmanager
def output_file(
    destination: Path,
    mode: str,
    *,
    encoding: str | None = None,
    newline: str | None = None,
) -> Iterator[IO]:
    """Заменить выходной файл после успешной записи временного файла."""
    temporary = NamedTemporaryFile(
        dir=destination.parent,
        mode=mode,
        encoding=encoding,
        newline=newline,
        delete=False,
    )
    path = Path(temporary.name)
    try:
        with temporary:
            yield temporary
        path.replace(destination)
    finally:
        path.unlink(missing_ok=True)
