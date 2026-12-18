import tempfile
from pathlib import Path

from report import FileLicenseRepository, JsonSerializer, License


def test_recovery():
    with tempfile.TemporaryDirectory() as tmp_dir:
        target = Path(tmp_dir) / "licenses.json"
        repo = FileLicenseRepository(target, JsonSerializer())

        first = [License("L-1", "HR", "active", 10.0)]
        second = [License("L-1", "HR", "active", 20.0)]

        repo.save(first)
        repo.save(second)  # створюється .bak з first

        # Ламаємо основний файл, щоб перевірити відновлення
        target.write_text("{broken json", encoding="utf-8")

        restored = repo.load()
        assert len(restored) == 1
        assert restored[0].seats == 10.0
        print("Тест відновлення пройшов!")


if __name__ == "__main__":
    test_recovery()