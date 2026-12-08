"""Сверка кодировки с двоичной спецификацией."""

from pathlib import Path
import unittest

from uvm.assembler import assemble
from uvm.machine_code import decode, encode, format_bytes

SPEC = Path(__file__).resolve().parents[1] / "examples" / "spec.asm"

EXPECTED_CODE = (
    "12 3A 00 00 A0 5F 00 00 00",
    "69 3A 00 00 E0 5C 3C 00 00 00",
    "8A 6D 00 00 20 58 00 00 00",
    "8D 2B 00 00 E0 03 00 00 C0 22 00 00 00",
)


class MachineCodeTests(unittest.TestCase):
    """Машинный код содержит все поля и правильное число байтов."""

    def test_exact_specification_bytes(self):
        """Все четыре последовательности совпадают с PDF побайтно."""
        program = assemble(SPEC.read_text(encoding="utf-8"))
        self.assertEqual(
            [encode(instruction) for instruction in program],
            [bytes.fromhex(line) for line in EXPECTED_CODE],
        )

    def test_maximum_unsigned_operands(self):
        """Старшие биты 32-битных полей не теряются при упаковке."""
        instruction, = assemble("LOAD 4294967295, 4294967295")
        expected = bytes.fromhex("F2 FF FF FF FF FF FF FF 1F")
        self.assertEqual(encode(instruction), expected)

    def test_format_uses_two_hex_digits_per_byte(self):
        """Байты форматируются с префиксом 0x и ведущим нулём."""
        self.assertEqual(
            format_bytes(bytes.fromhex("00 04 AB")), "0x00, 0x04, 0xAB"
        )

    def test_decode_stream_of_different_lengths(self):
        """Смещение берётся из фактической длины каждой команды."""
        program = assemble(SPEC.read_text(encoding="utf-8"))
        stream = bytes.fromhex(" ".join(EXPECTED_CODE))
        offset = 0
        for expected in program:
            actual, offset = decode(stream, offset)
            self.assertEqual(actual, expected)
        self.assertEqual(offset, len(stream))

    def test_decode_rejects_malformed_code(self):
        """Неизвестный код, обрезанные команды и свободные биты выявляются."""
        cases = [
            (bytes.fromhex("00"), "неизвестный код"),
            (bytes.fromhex("12"), "неполная команда"),
            (
                bytes.fromhex("12 00 00 00 00 00 00 00 80"),
                "ненулевые резервные биты",
            ),
        ]
        for stream, message in cases:
            with self.subTest(stream=stream):
                with self.assertRaisesRegex(ValueError, f"байт 0: {message}"):
                    decode(stream, 0)
