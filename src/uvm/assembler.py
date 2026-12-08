"""Трансляция ассемблерного текста в команды УВМ."""

import argparse
from pathlib import Path
import sys

from .instructions import FIELD_NAMES, Instruction, Opcode
from .machine_code import encode, format_bytes
from .output import check_output_path, output_file


def _parse_operand(text: str) -> int:
    """Прочитать десятичный неотрицательный операнд."""
    digits = text.strip()
    if not (digits.isascii() and digits.isdecimal()):
        raise ValueError(f"ожидалось десятичное целое, получено {text!r}")
    return int(digits.lstrip("0") or "0")


def parse_instruction(text: str) -> Instruction:
    """Преобразовать одну команду без комментария в набор полей."""
    mnemonic, *arguments = text.split(maxsplit=1)
    try:
        opcode = Opcode[mnemonic.upper()]
    except KeyError:
        raise ValueError(f"неизвестная команда {mnemonic!r}") from None
    operands = ()
    if arguments:
        operands = tuple(map(_parse_operand, arguments[0].split(",")))
    return Instruction(opcode, operands)


def assemble(source: str) -> list[Instruction]:
    """Пропустить комментарии и разобрать программу с номерами строк."""
    program = []
    for line_number, line in enumerate(source.splitlines(), start=1):
        command = line.partition(";")[0].strip()
        if not command:
            continue
        try:
            program.append(parse_instruction(command))
        except ValueError as error:
            raise ValueError(f"строка {line_number}: {error}") from None
    return program


def format_fields(instruction: Instruction) -> str:
    """Представить поля A–D в формате из сборника."""
    values = (int(instruction.opcode), *instruction.operands)
    fields = zip(FIELD_NAMES, values)
    return ", ".join(f"{key}={value}" for key, value in fields)


def main(argv: list[str] | None = None) -> int:
    """Ассемблировать файл и вывести число команд и контрольные байты."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ, вариант 12")
    parser.add_argument("-i", "--input", required=True, type=Path)
    parser.add_argument("-o", "--output", required=True, type=Path)
    parser.add_argument("-t", "--test", action="store_true")
    args = parser.parse_args(argv)
    try:
        check_output_path(args.input, args.output)
        program = assemble(args.input.read_text(encoding="utf-8"))
        encoded = [encode(instruction) for instruction in program]
        with output_file(args.output, "wb") as stream:
            stream.write(b"".join(encoded))
    except (OSError, ValueError) as error:
        print(f"{args.input}: {error}", file=sys.stderr)
        return 1
    if args.test:
        for machine_code in encoded:
            print(format_bytes(machine_code))
    print(f"Ассемблировано команд: {len(program)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
