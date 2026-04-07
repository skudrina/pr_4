import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path

EXPECTED_COLUMNS = ("Товар", "Количество", "Цена_за_единицу")


def load_sales_data(csv_path: Path) -> list[dict[str, Decimal | str]]:
    try:
        with csv_path.open("r", encoding="utf-8", newline="") as csvfile:
            reader = csv.DictReader(csvfile, skipinitialspace=True)
            if reader.fieldnames is None:
                raise ValueError("CSV-файл пуст.")

            actual_columns = tuple(column.strip() for column in reader.fieldnames)
            if actual_columns != EXPECTED_COLUMNS:
                raise ValueError(
                    "Неверные колонки в CSV-файле. "
                    f"Ожидались {EXPECTED_COLUMNS}, получены {actual_columns}."
                )

            sales: list[dict[str, Decimal | str]] = []
            for row_number, row in enumerate(reader, start=2):
                try:
                    product = row["Товар"].strip()
                    quantity = Decimal(row["Количество"].strip())
                    unit_price = Decimal(row["Цена_за_единицу"].strip())
                except (AttributeError, InvalidOperation, KeyError) as error:
                    raise ValueError(
                        f"Некорректные числовые данные в строке {row_number}: {row}"
                    ) from error

                sales.append(
                    {
                        "product": product,
                        "quantity": quantity,
                        "unit_price": unit_price,
                        "total": quantity * unit_price,
                    }
                )
    except FileNotFoundError as error:
        raise FileNotFoundError(f"Файл '{csv_path}' не найден.") from error
    except OSError as error:
        raise OSError(f"Ошибка чтения файла '{csv_path}': {error}") from error

    return sales


def format_number(value: Decimal) -> str:
    normalized = value.quantize(Decimal("0.01"))
    return f"{normalized:,.2f}".replace(",", " ")


def print_report(sales: list[dict[str, Decimal | str]]) -> None:
    headers = ("Товар", "Количество", "Цена за единицу", "Стоимость")
    rows = [
        (
            str(item["product"]),
            format_number(item["quantity"]),
            format_number(item["unit_price"]),
            format_number(item["total"]),
        )
        for item in sales
    ]

    widths = [
        max(len(headers[index]), *(len(row[index]) for row in rows))
        for index in range(len(headers))
    ]

    header_line = " | ".join(
        headers[index].ljust(widths[index]) for index in range(len(headers))
    )
    separator_line = "-+-".join("-" * widths[index] for index in range(len(headers)))

    print(header_line)
    print(separator_line)
    for row in rows:
        print(
            " | ".join(
                row[index].ljust(widths[index]) if index == 0 else row[index].rjust(widths[index])
                for index in range(len(headers))
            )
        )

    total_revenue = sum(item["total"] for item in sales if isinstance(item["total"], Decimal))
    print(f"\nОбщая выручка: {format_number(total_revenue)}")


def main() -> None:
    csv_path = Path(__file__).with_name("sales.csv")

    try:
        sales = load_sales_data(csv_path)
        if not sales:
            print("CSV-файл не содержит данных о продажах.")
            return
        print_report(sales)
    except (FileNotFoundError, OSError, ValueError) as error:
        print(f"Ошибка: {error}")


if __name__ == "__main__":
    main()
