"""Проверки синтаксиса и промежуточного представления."""

from pathlib import Path
import unittest

from uvm.assembler import assemble, format_fields
from uvm.instructions import Instruction, Opcode

SPEC = Path(__file__).resolve().parents[1] / "examples" / "spec.asm"


class AssemblerTests(unittest.TestCase):
    """Ассемблер проверяет поля каждой команды и точку ошибки."""

    def test_specification_fields(self):
        """Все четыре команды дают контрольные значения полей A–D."""
        program = assemble(SPEC.read_text(encoding="utf-8"))
        self.assertEqual(
            [format_fields(instruction) for instruction in program],
            [
                "A=18, B=464, C=765",
                "A=9, B=467, C=231, D=482",
                "A=10, B=876, C=705",
                "A=13, B=348, C=31, D=278",
            ],
        )

    def test_comments_spacing_and_case(self):
        """Пробелы, регистр мнемоник и комментарии не меняют поля."""
        self.assertEqual(
            assemble(" ; начало\n  LoAd\t1, 0002 ; значение\n\n"),
            [Instruction(Opcode.LOAD, (1, 2))],
        )

    def test_wrong_mnemonic_and_operands(self):
        """Синтаксические ошибки сопровождаются номером строки."""
        cases = {
            "STORE 1, 2": "неизвестная команда",
            "LOAD": "LOAD ожидает 2 арг",
            "LOAD 1, 2, 3": "LOAD ожидает 2 арг",
            "LOAD 1,": "ожидалось десятичное",
            "LOAD 1 2": "ожидалось десятичное",
            "LOAD 1, -2": "ожидалось десятичное",
            "READ 1, 256, 2": "поле C вне диапазона",
            "WRITE 4294967296, 0": "поле B вне диапазона",
        }
        for command, message in cases.items():
            with self.subTest(command=command):
                with self.assertRaisesRegex(ValueError, f"строка 2: {message}"):
                    assemble(f"; пример\n{command}")
