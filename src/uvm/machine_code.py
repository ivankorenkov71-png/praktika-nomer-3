"""Двоичное представление команд УВМ варианта № 12."""

from .instructions import (
    MIN_FIELD, OPCODE_BITS, OPERAND_BITS, Instruction, Opcode,
)

BYTE_BITS = 8
BYTE_ORDER = "little"
OPCODE_MASK = (1 << OPCODE_BITS) - 1


def instruction_size(opcode: Opcode) -> int:
    """Вернуть размер команды в байтах с округлением вверх."""
    bits = OPCODE_BITS + sum(OPERAND_BITS[opcode])
    return (bits + BYTE_BITS - 1) // BYTE_BITS


def encode(instruction: Instruction) -> bytes:
    """Упаковать поля от младших битов к старшим и вернуть байты."""
    word = int(instruction.opcode)
    position = OPCODE_BITS
    widths = OPERAND_BITS[instruction.opcode]
    for operand, width in zip(instruction.operands, widths):
        word |= operand << position
        position += width
    return word.to_bytes(instruction_size(instruction.opcode), BYTE_ORDER)


def format_bytes(machine_code: bytes) -> str:
    """Напечатать байты команды в формате контрольного примера."""
    return ", ".join(f"0x{byte:02X}" for byte in machine_code)


def decode(machine_code: bytes, offset: int) -> tuple[Instruction, int]:
    """Декодировать одну команду и вернуть смещение следующей."""
    if not MIN_FIELD <= offset < len(machine_code):
        raise ValueError(f"байт {offset}: команда вне границ файла")
    numeric_opcode = machine_code[offset] & OPCODE_MASK
    try:
        opcode = Opcode(numeric_opcode)
    except ValueError:
        raise ValueError(
            f"байт {offset}: неизвестный код операции {numeric_opcode}"
        ) from None
    end = offset + instruction_size(opcode)
    if end > len(machine_code):
        raise ValueError(f"байт {offset}: неполная команда {opcode.name}")
    word = int.from_bytes(machine_code[offset:end], BYTE_ORDER) >> OPCODE_BITS
    operands = []
    for width in OPERAND_BITS[opcode]:
        operands.append(word & ((1 << width) - 1))
        word >>= width
    if word:
        raise ValueError(f"байт {offset}: ненулевые резервные биты")
    return Instruction(opcode, tuple(operands)), end
