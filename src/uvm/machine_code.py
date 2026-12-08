"""Двоичное представление команд УВМ варианта № 12."""

from .instructions import OPCODE_BITS, OPERAND_BITS, Instruction, Opcode

BYTE_BITS = 8
BYTE_ORDER = "little"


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
