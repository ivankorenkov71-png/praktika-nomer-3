"""Выполнение команд памяти и сохранение дампа данных в CSV."""

import argparse
import csv
from pathlib import Path
import sys

from .instructions import MAX_ADDRESS, MIN_FIELD, Instruction, Opcode
from .machine_code import decode
from .output import check_output_path, output_file

INITIAL_CELL_VALUE = 0


def _execute_instruction(
    instruction: Instruction, data: dict[int, int]
) -> None:
    """Вычислить адрес назначения и записать результат команды в память."""
    match instruction.opcode:
        case Opcode.LOAD:
            address, value = instruction.operands
        case Opcode.READ:
            pointer, displacement, address = instruction.operands
            source = data.get(pointer, INITIAL_CELL_VALUE) + displacement
            if source > MAX_ADDRESS:
                raise ValueError(f"адрес чтения {source} вне 32 бит")
            value = data.get(source, INITIAL_CELL_VALUE)
        case Opcode.WRITE:
            pointer, source = instruction.operands
            address = data.get(pointer, INITIAL_CELL_VALUE)
            value = data.get(source, INITIAL_CELL_VALUE)
        case Opcode.ADD:
            raise ValueError("выполнение ADD относится к этапу 4")
    data[address] = value


def execute(machine_code: bytes) -> dict[int, int]:
    """Выполнять команды из неизменяемого кода в отдельной памяти данных."""
    data: dict[int, int] = {}
    offset = 0
    while offset < len(machine_code):
        instruction, next_offset = decode(machine_code, offset)
        try:
            _execute_instruction(instruction, data)
        except ValueError as error:
            raise ValueError(f"байт {offset}: {error}") from None
        offset = next_offset
    return data


def parse_range(text: str) -> range:
    """Разобрать включительный диапазон вида НАЧАЛО:КОНЕЦ."""
    try:
        start, end = map(int, text.split(":"))
    except ValueError:
        raise argparse.ArgumentTypeError(
            "ожидался диапазон НАЧАЛО:КОНЕЦ"
        ) from None
    if not MIN_FIELD <= start <= end <= MAX_ADDRESS:
        raise argparse.ArgumentTypeError(
            f"требуется 0 <= НАЧАЛО <= КОНЕЦ <= {MAX_ADDRESS}"
        )
    return range(start, end + 1)


def dump_csv(path: Path, data: dict[int, int], addresses: range) -> None:
    """Записать указанный диапазон памяти в порядке возрастания адресов."""
    with output_file(path, "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("address", "value"))
        writer.writerows(
            (address, data.get(address, INITIAL_CELL_VALUE))
            for address in addresses
        )


def main(argv: list[str] | None = None) -> int:
    """Выполнить двоичную программу и сохранить указанный диапазон памяти."""
    parser = argparse.ArgumentParser(description="Интерпретатор УВМ")
    parser.add_argument("-i", "--input", required=True, type=Path)
    parser.add_argument("-o", "--output", required=True, type=Path)
    parser.add_argument(
        "-r", "--range", required=True, type=parse_range,
        metavar="НАЧАЛО:КОНЕЦ",
    )
    args = parser.parse_args(argv)
    try:
        check_output_path(args.input, args.output)
        data = execute(args.input.read_bytes())
        dump_csv(args.output, data, args.range)
    except (OSError, ValueError) as error:
        print(f"{args.input}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
