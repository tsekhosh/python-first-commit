from pathlib import Path

from report import (
    FileLicenseRepository,
    JsonSerializer,
    MemoryLicenseRepository,
    run_report,
)

if __name__ == "__main__":
    csv_file = Path("licenses_sample.csv")

    file_repo = FileLicenseRepository("data/licenses.json", JsonSerializer())
    run_report(file_repo, csv_file, "data/chart_file.png")

    mem_repo = MemoryLicenseRepository()
    run_report(mem_repo, csv_file, "data/chart_memory.png")

    print("Готово з main.py!")