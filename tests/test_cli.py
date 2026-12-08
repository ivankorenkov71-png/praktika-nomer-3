"""Сквозные проверки интерфейсов командной строки УВМ."""

import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_interpreter import COPY
from test_machine_code import EXPECTED_CODE, SPEC


def run_cli(module: str, *arguments: str) -> subprocess.CompletedProcess[str]:
    """Выполнить CLI тем же интерпретатором Python, что запускает тесты."""
    return subprocess.run(
        [sys.executable, "-m", f"uvm.{module}", *arguments],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=10,
        check=False,
    )


class AssemblerCliTests(unittest.TestCase):
    """Проверить бинарный вывод и диагностику ассемблера."""

    def test_write_binary_and_print_test_bytes(self):
        """Результат записывается, а режим тестирования показывает байты."""
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "машинный код.bin"
            args = ("-i", str(SPEC), "-o", str(output))
            result = run_cli("assembler", *args, "--test")
            self.assertEqual(result.returncode, 0, result.stderr)
            expected = bytes.fromhex(" ".join(EXPECTED_CODE))
            self.assertEqual(output.read_bytes(), expected)
            expected_lines = [
                ", ".join(f"0x{byte}" for byte in line.split())
                for line in EXPECTED_CODE
            ]
            self.assertEqual(
                result.stdout.splitlines(),
                [*expected_lines, "Ассемблировано команд: 4"],
            )
            normal = run_cli("assembler", *args)
            self.assertEqual(normal.returncode, 0, normal.stderr)
            self.assertEqual(normal.stdout, "Ассемблировано команд: 4\n")

    def test_error_preserves_existing_output(self):
        """Ошибочный исходник не заменяет предыдущий двоичный файл."""
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.asm"
            output = Path(folder) / "program.bin"
            source.write_text("LOAD 1, -2", encoding="utf-8")
            output.write_bytes(b"old")
            result = run_cli("assembler", "-i", str(source), "-o", str(output))
            self.assertEqual(result.returncode, 1)
            self.assertIn("строка 1", result.stderr)
            self.assertEqual(output.read_bytes(), b"old")


class InterpreterCliTests(unittest.TestCase):
    """Проверить разбор аргументов и фактическое содержимое CSV."""

    def test_copy_assembly_to_csv(self):
        """Диапазон вывода включает обе границы и начальные нули."""
        with tempfile.TemporaryDirectory() as folder:
            program = Path(folder) / "copy.bin"
            dump = Path(folder) / "copy.csv"
            assembled = run_cli(
                "assembler", "-i", str(COPY), "-o", str(program),
            )
            self.assertEqual(assembled.returncode, 0, assembled.stderr)
            result = run_cli(
                "interpreter", "-i", str(program), "-o", str(dump),
                "--range", "199:205",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            with dump.open(encoding="utf-8", newline="") as stream:
                self.assertEqual(
                    list(csv.reader(stream)),
                    [
                        ["address", "value"],
                        ["199", "0"], ["200", "11"], ["201", "22"],
                        ["202", "0"], ["203", "44"], ["204", "55"],
                        ["205", "0"],
                    ],
                )

    def test_invalid_ranges_do_not_create_output(self):
        """Отклоняются обратный диапазон, отрицательные и лишние адреса."""
        with tempfile.TemporaryDirectory() as folder:
            binary = Path(folder) / "empty.bin"
            dump = Path(folder) / "data.csv"
            binary.write_bytes(b"")
            for address_range in ("5:4", "0:4294967296", "-1:2", "7"):
                with self.subTest(address_range=address_range):
                    result = run_cli(
                        "interpreter", "-i", str(binary), "-o", str(dump),
                        f"--range={address_range}",
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertFalse(dump.exists())

    def test_failed_execution_preserves_last_dump(self):
        """Битая программа не заменяет предыдущий дамп."""
        with tempfile.TemporaryDirectory() as folder:
            binary = Path(folder) / "bad.bin"
            dump = Path(folder) / "data.csv"
            binary.write_bytes(bytes.fromhex("12"))
            dump.write_text("address,value\n0,100\n", encoding="utf-8")
            result = run_cli(
                "interpreter", "-i", str(binary), "-o", str(dump), "-r", "0:0",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("неполная команда", result.stderr)
            self.assertEqual(
                dump.read_text(encoding="utf-8"), "address,value\n0,100\n"
            )
