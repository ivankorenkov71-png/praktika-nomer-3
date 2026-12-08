"""Проверки исполнения команд и разделения кода и данных."""

from pathlib import Path
import unittest

from uvm.assembler import assemble
from uvm.interpreter import execute
from uvm.machine_code import encode

COPY = Path(__file__).resolve().parents[1] / "examples" / "copy.asm"


def compile_source(source: str) -> bytes:
    """Собрать исходный текст для тестов выполнения."""
    return b"".join(encode(instruction) for instruction in assemble(source))


class InterpreterTests(unittest.TestCase):
    """Проверить прямую запись, косвенные обращения и ошибки выполнения."""

    def test_copy_array_and_preserve_source(self):
        """Копия массива совпадает с исходником, включая нулевой элемент."""
        program = compile_source(COPY.read_text(encoding="utf-8"))
        memory = execute(program)
        expected = [11, 22, 0, 44, 55]
        self.assertEqual([memory[i] for i in range(100, 105)], expected)
        self.assertEqual([memory[i] for i in range(200, 205)], expected)

    def test_data_at_address_zero_is_independent_of_bytecode(self):
        """Запись данных в нулевой адрес не меняет байты программы."""
        program = compile_source("LOAD 0, 9\nLOAD 1, 7\nWRITE 0, 1")
        self.assertEqual(execute(program), {0: 9, 1: 7, 9: 7})
        self.assertEqual(execute(compile_source("READ 0, 9, 2")), {2: 0})

    def test_read_unsigned_max_offset(self):
        """Смещение READ для старшего разряда остаётся неотрицательным."""
        source = "LOAD 1, 100\nLOAD 355, 88\nREAD 1, 255, 2"
        self.assertEqual(execute(compile_source(source))[2], 88)

    def test_unwritten_data_is_zero(self):
        """Чтение ячейки без записи возвращает начальное значение ноль."""
        self.assertEqual(execute(compile_source("READ 1, 20, 2")), {2: 0})

    def test_indirect_read_beyond_32_bits_is_an_error(self):
        """Проверка выполняется и для адреса, вычисленного во время работы."""
        source = "LOAD 1, 4294967295\nREAD 1, 1, 2"
        with self.assertRaisesRegex(ValueError, "байт 9: адрес чтения"):
            execute(compile_source(source))

    def test_add_reports_its_stage(self):
        """ADD читается из кода, а выполнение сообщает о границе этапа."""
        with self.assertRaisesRegex(ValueError, "ADD относится к этапу 4"):
            execute(compile_source("ADD 1, 2, 3"))
