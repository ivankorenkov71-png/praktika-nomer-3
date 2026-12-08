"""Сквозные проверки интерфейсов командной строки УВМ."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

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
