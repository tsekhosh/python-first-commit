from abc import ABC, abstractmethod
import json
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd


# --- 1. Модель даних (що таке одна ліцензія) ---
class License:
    def __init__(self, license_id, department, status, seats):
        self.license_id = license_id
        self.department = department
        self.status = status
        self.seats = seats

    def to_dict(self):
        return {
            "license_id": self.license_id,
            "department": self.department,
            "status": self.status,
            "seats": self.seats,
        }


# --- 2. Серіалізатор (окремо від моделі: переводить у JSON і назад) ---
class JsonSerializer:
    def serialize(self, licenses):
        items = []
        for lic in licenses:
            items.append(lic.to_dict())
        return json.dumps(items, ensure_ascii=False, indent=2)

    def deserialize(self, text):
        raw_items = json.loads(text)
        result = []
        for item in raw_items:
            lic = License(
                license_id=item["license_id"],
                department=item["department"],
                status=item["status"],
                seats=item["seats"],
            )
            result.append(lic)
        return result


# --- 3. Абстрактний Repository (контракт сховища) ---
class LicenseRepository(ABC):
    @abstractmethod
    def save(self, licenses):
        pass

    @abstractmethod
    def load(self):
        pass


# --- 4. Файлове сховище з бекапом після збою ---
class FileLicenseRepository(LicenseRepository):
    def __init__(self, file_path, serializer):
        self.file_path = Path(file_path)
        self.backup_path = Path(str(file_path) + ".bak")
        self.serializer = serializer

    def save(self, licenses):
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        text = self.serializer.serialize(licenses)

        # Якщо файл уже існує — спочатку зберігаємо його як резервну копію
        if self.file_path.exists():
            old_text = self.file_path.read_text(encoding="utf-8")
            self.backup_path.write_text(old_text, encoding="utf-8")

        # Записуємо новий стан
        self.file_path.write_text(text, encoding="utf-8")

    def load(self):
        # Спочатку пробуємо прочитати основний файл
        if self.file_path.exists():
            try:
                text = self.file_path.read_text(encoding="utf-8")
                return self.serializer.deserialize(text)
            except Exception:
                print("УВАГА: основний файл пошкоджено, відновлюю з .bak")

        # Якщо збій — відновлюємо з бекапу
        if self.backup_path.exists():
            text = self.backup_path.read_text(encoding="utf-8")
            records = self.serializer.deserialize(text)
            self.file_path.write_text(text, encoding="utf-8")
            return records

        return []


# --- 5. Друге сховище (доказ, що бізнес-логіка не змінюється) ---
class MemoryLicenseRepository(LicenseRepository):
    def __init__(self):
        self.storage = []

    def save(self, licenses):
        self.storage = [License(**lic.to_dict()) for lic in licenses]

    def load(self):
        return [License(**lic.to_dict()) for lic in self.storage]


# --- 6. Завантаження і чистка NaN ---
def load_and_clean_data(csv_path):
    df = pd.read_csv(csv_path)

    # Заповнюємо пропуски у відділах і статусах
    df["department"] = df["department"].fillna("UNKNOWN")
    df["status"] = df["status"].fillna("UNKNOWN")

    # Перетворюємо seats на числа; некоректні/порожні -> 0
    df["seats"] = pd.to_numeric(df["seats"], errors="coerce").fillna(0)
    return df


# --- 7. Перевірка інваріанту ---
def check_sum_invariant(df, group_col="department", value_col="seats"):
    grouped_sums = df.groupby(group_col)[value_col].sum()
    total_from_groups = grouped_sums.sum()
    total_from_column = df[value_col].sum()

    print(f"Сума по групах: {total_from_groups}, сума колонки: {total_from_column}")
    assert abs(total_from_groups - total_from_column) < 1e-9, "Інваріант порушено!"


# --- 8. Перетворення DataFrame <-> License ---
def df_to_licenses(df):
    licenses = []
    for _, row in df.iterrows():
        lic = License(
            license_id=str(row["license_id"]),
            department=str(row["department"]),
            status=str(row["status"]),
            seats=float(row["seats"]),
        )
        licenses.append(lic)
    return licenses


def licenses_to_df(licenses):
    rows = [lic.to_dict() for lic in licenses]
    return pd.DataFrame(rows)


# --- 9. Графік ---
def build_chart(df, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    summary = df.groupby("department")["seats"].sum()
    summary.plot(kind="bar", title="Кількість ліцензій за відділами")
    plt.ylabel("seats")
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


# --- 10. Головний сценарій звіту ---
def run_report(repo, csv_path, chart_path):
    # Крок А: завантажити і почистити
    cleaned_df = load_and_clean_data(csv_path)

    # Крок Б: перевірити інваріант до збереження
    check_sum_invariant(cleaned_df)

    # Крок В: зберегти через Repository і зчитати назад
    licenses = df_to_licenses(cleaned_df)
    repo.save(licenses)
    loaded_licenses = repo.load()

    # Крок Г: перевірити інваріант після відновлення і побудувати графік
    restored_df = licenses_to_df(loaded_licenses)
    check_sum_invariant(restored_df)
    build_chart(restored_df, chart_path)


if __name__ == "__main__":
    csv_file = Path("licenses_sample.csv")

    file_repo = FileLicenseRepository("data/licenses.json", JsonSerializer())
    run_report(file_repo, csv_file, "data/chart_file.png")

    mem_repo = MemoryLicenseRepository()
    run_report(mem_repo, csv_file, "data/chart_memory.png")

    print("Готово!")