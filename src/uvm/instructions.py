"""Коды команд и промежуточное представление УВМ."""

from dataclasses import dataclass
from enum import IntEnum

OPCODE_BITS = 5
ADDRESS_BITS = 32
CONSTANT_BITS = 32
OFFSET_BITS = 8
MIN_FIELD = 0
MAX_ADDRESS = (1 << ADDRESS_BITS) - 1


class Opcode(IntEnum):
    """Мнемоники и значения поля A."""

    LOAD = 18
    READ = 9
    WRITE = 10
    ADD = 13


OPERAND_BITS = {
    Opcode.LOAD: (ADDRESS_BITS, CONSTANT_BITS),
    Opcode.READ: (ADDRESS_BITS, OFFSET_BITS, ADDRESS_BITS),
    Opcode.WRITE: (ADDRESS_BITS, ADDRESS_BITS),
    Opcode.ADD: (ADDRESS_BITS, ADDRESS_BITS, ADDRESS_BITS),
}
FIELD_NAMES = "ABCD"


@dataclass(frozen=True)
class Instruction:
    """Код операции и значения полей B, C и, при наличии, D."""

    opcode: Opcode
    operands: tuple[int, ...]

    def __post_init__(self) -> None:
        """Проверить количество операндов и диапазон каждого поля."""
        widths = OPERAND_BITS[self.opcode]
        if len(self.operands) != len(widths):
            raise ValueError(f"{self.opcode.name} ожидает {len(widths)} арг.")
        fields = zip(FIELD_NAMES[1:], self.operands, widths)
        for name, value, width in fields:
            limit = (1 << width) - 1
            if not MIN_FIELD <= value <= limit:
                raise ValueError(f"поле {name} вне диапазона 0..{limit}")
