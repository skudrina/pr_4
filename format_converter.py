import argparse
import csv
import json
import logging
import re
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SUPPORTED_FORMATS = {"json", "csv", "txt"}
LOG_PATH = Path(__file__).with_name("converter_log.txt")
SCALAR_PATTERN_INT = re.compile(r"-?\d+")
SCALAR_PATTERN_FLOAT = re.compile(r"-?\d+\.\d+")

logging.basicConfig(
    filename=LOG_PATH,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    encoding="utf-8",
)


@dataclass
class TableData:
    headers: list[str]
    rows: list[dict[str, str]]


def validate_format(format_name: str) -> str:
    normalized = format_name.strip().lower()
    if normalized not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Неподдерживаемый формат '{format_name}'. "
            f"Доступные форматы: {', '.join(sorted(SUPPORTED_FORMATS))}."
        )
    return normalized


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Конвертер между форматами JSON, CSV и TXT."
    )
    parser.add_argument("--source-format", help="Исходный формат: json, csv или txt.")
    parser.add_argument("--target-format", help="Целевой формат: json, csv или txt.")
    parser.add_argument("--source-path", help="Путь к исходному файлу.")
    parser.add_argument("--target-path", help="Путь для сохранения результата.")
    return parser.parse_args()


def prompt_for_parameters() -> tuple[str, str, Path, Path]:
    print("Поддерживаемые форматы: json, csv, txt")
    source_format = validate_format(input("Введите исходный формат: "))
    target_format = validate_format(input("Введите целевой формат: "))
    source_path = Path(input("Введите путь к исходному файлу: ").strip())
    target_path = Path(input("Введите путь для сохранения результата: ").strip())
    return source_format, target_format, source_path, target_path


def resolve_parameters(args: argparse.Namespace) -> tuple[str, str, Path, Path]:
    required_args = (
        args.source_format,
        args.target_format,
        args.source_path,
        args.target_path,
    )
    if all(required_args):
        return (
            validate_format(args.source_format),
            validate_format(args.target_format),
            Path(args.source_path),
            Path(args.target_path),
        )
    if any(required_args):
        raise ValueError(
            "Либо передайте все параметры командной строки, либо запустите программу без них."
        )
    return prompt_for_parameters()


def read_json(source_path: Path) -> Any:
    try:
        with source_path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError as error:
        raise FileNotFoundError(f"JSON-файл '{source_path}' не найден.") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"Некорректный JSON в файле '{source_path}': {error}") from error
    except OSError as error:
        raise OSError(f"Не удалось прочитать файл '{source_path}': {error}") from error


def write_json(target_path: Path, data: list[dict[str, Any]]) -> None:
    try:
        with target_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)
    except OSError as error:
        raise OSError(f"Не удалось записать JSON-файл '{target_path}': {error}") from error


def read_csv(source_path: Path) -> TableData:
    try:
        with source_path.open("r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            if reader.fieldnames is None:
                raise ValueError("CSV-файл пуст.")

            original_headers = reader.fieldnames
            headers = [header.strip() for header in original_headers]
            if not all(headers):
                raise ValueError("CSV-файл содержит пустые названия колонок.")

            rows: list[dict[str, str]] = []
            for row_number, row in enumerate(reader, start=2):
                if None in row or any(value is None for value in row.values()):
                    raise ValueError(
                        f"Несовпадающее количество колонок в строке {row_number} CSV-файла."
                    )

                rows.append(
                    {
                        headers[index]: row[original_headers[index]].strip()
                        for index in range(len(headers))
                    }
                )

            return TableData(headers=headers, rows=rows)
    except FileNotFoundError as error:
        raise FileNotFoundError(f"CSV-файл '{source_path}' не найден.") from error
    except OSError as error:
        raise OSError(f"Не удалось прочитать файл '{source_path}': {error}") from error


def write_csv(target_path: Path, table: TableData) -> None:
    try:
        with target_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=table.headers)
            writer.writeheader()
            for row in table.rows:
                writer.writerow(row)
    except OSError as error:
        raise OSError(f"Не удалось записать CSV-файл '{target_path}': {error}") from error


def parse_txt_row(line: str) -> list[str]:
    if "|" not in line:
        raise ValueError("TXT-таблица должна использовать символ '|' как разделитель колонок.")
    return [part.strip() for part in line.split("|")]


def is_separator_line(line: str) -> bool:
    return set(line.strip()) <= {"-", "+", "|", " "}


def read_txt(source_path: Path) -> TableData:
    try:
        lines = source_path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError as error:
        raise FileNotFoundError(f"TXT-файл '{source_path}' не найден.") from error
    except OSError as error:
        raise OSError(f"Не удалось прочитать файл '{source_path}': {error}") from error

    meaningful_lines = [line.rstrip() for line in lines if line.strip()]
    if not meaningful_lines:
        raise ValueError("TXT-файл пуст.")

    headers = parse_txt_row(meaningful_lines[0])
    if not all(headers):
        raise ValueError("TXT-таблица содержит пустые названия колонок.")

    data_lines = meaningful_lines[1:]
    if data_lines and is_separator_line(data_lines[0]):
        data_lines = data_lines[1:]

    rows: list[dict[str, str]] = []
    for index, line in enumerate(data_lines, start=2):
        values = parse_txt_row(line)
        if len(values) != len(headers):
            raise ValueError(
                f"Несовпадающее количество колонок в строке {index} TXT-файла."
            )
        rows.append(dict(zip(headers, values)))

    return TableData(headers=headers, rows=rows)


def write_txt(target_path: Path, table: TableData) -> None:
    widths = []
    for header in table.headers:
        width = len(header)
        for row in table.rows:
            width = max(width, len(row.get(header, "")))
        widths.append(width)

    lines = []
    header_line = " | ".join(
        table.headers[index].ljust(widths[index]) for index in range(len(table.headers))
    )
    separator_line = "-+-".join("-" * widths[index] for index in range(len(table.headers)))
    lines.append(header_line)
    lines.append(separator_line)

    for row in table.rows:
        lines.append(
            " | ".join(
                row.get(table.headers[index], "").ljust(widths[index])
                for index in range(len(table.headers))
            )
        )

    try:
        target_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError as error:
        raise OSError(f"Не удалось записать TXT-файл '{target_path}': {error}") from error


def normalize_json_records(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, list):
        records = data
    else:
        records = [data]

    normalized_records: list[dict[str, Any]] = []
    for item in records:
        if isinstance(item, dict):
            normalized_records.append(item)
        else:
            normalized_records.append({"value": item})
    return normalized_records


def serialize_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def json_to_table(data: Any) -> TableData:
    records = normalize_json_records(data)
    headers = ["__record_id", "__list_fields"]
    rows: list[dict[str, str]] = []

    for record_id, record in enumerate(records, start=1):
        prepared_values: dict[str, list[str]] = {}
        multi_value_lengths: set[int] = set()
        list_fields: list[str] = []

        for key, value in record.items():
            if key not in headers:
                headers.append(key)

            if isinstance(value, list):
                list_fields.append(key)
                serialized_list = [serialize_cell(item) for item in value] or [""]
                prepared_values[key] = serialized_list
                if len(serialized_list) > 1:
                    multi_value_lengths.add(len(serialized_list))
            else:
                prepared_values[key] = [serialize_cell(value)]

        if len(multi_value_lengths) > 1:
            raise ValueError(
                f"Запись с идентификатором {record_id} содержит списки разной длины, "
                "которые невозможно корректно развернуть в таблицу."
            )

        row_count = max((len(values) for values in prepared_values.values()), default=1)
        for key, values in prepared_values.items():
            if len(values) not in {1, row_count}:
                raise ValueError(
                    f"Поле '{key}' в записи {record_id} имеет длину списка, "
                    "несовместимую с другими полями."
                )

        for row_index in range(row_count):
            row = {
                "__record_id": str(record_id),
                "__list_fields": ",".join(list_fields),
            }
            for key in record:
                values = prepared_values[key]
                row[key] = values[row_index] if len(values) > 1 else values[0]
            rows.append(row)

    return TableData(headers=headers, rows=rows)


def deserialize_cell(value: str) -> Any:
    stripped = value.strip()
    if stripped == "":
        return ""

    if (stripped.startswith("{") and stripped.endswith("}")) or (
        stripped.startswith("[") and stripped.endswith("]")
    ):
        try:
            return json.loads(stripped)
        except json.JSONDecodeError:
            return stripped

    lowered = stripped.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    if lowered == "null":
        return None
    if SCALAR_PATTERN_INT.fullmatch(stripped):
        try:
            return int(stripped)
        except ValueError:
            return stripped
    if SCALAR_PATTERN_FLOAT.fullmatch(stripped):
        try:
            return float(stripped)
        except ValueError:
            return stripped
    return stripped


def collapse_grouped_rows(table: TableData) -> list[dict[str, Any]]:
    if "__record_id" not in table.headers:
        return [
            {header: deserialize_cell(row.get(header, "")) for header in table.headers}
            for row in table.rows
        ]

    grouped_rows: OrderedDict[str, list[dict[str, str]]] = OrderedDict()
    for row in table.rows:
        record_id = row.get("__record_id", "")
        grouped_rows.setdefault(record_id, []).append(row)

    records: list[dict[str, Any]] = []
    data_headers = [
        header for header in table.headers if header not in {"__record_id", "__list_fields"}
    ]

    for rows in grouped_rows.values():
        record: dict[str, Any] = {}
        list_fields: list[str] = []
        for row in rows:
            raw_list_fields = row.get("__list_fields", "")
            for field_name in raw_list_fields.split(","):
                normalized_name = field_name.strip()
                if normalized_name and normalized_name not in list_fields:
                    list_fields.append(normalized_name)

        for header in data_headers:
            collected_values: list[Any] = []
            for row in rows:
                raw_value = row.get(header, "")
                if raw_value == "":
                    continue
                parsed_value = deserialize_cell(raw_value)
                if parsed_value not in collected_values:
                    collected_values.append(parsed_value)

            if header in list_fields:
                record[header] = collected_values
            elif not collected_values:
                record[header] = ""
            elif len(collected_values) == 1:
                record[header] = collected_values[0]
            else:
                record[header] = collected_values
        records.append(record)

    return records


def load_as_table(source_format: str, source_path: Path) -> TableData:
    if source_format == "json":
        return json_to_table(read_json(source_path))
    if source_format == "csv":
        return read_csv(source_path)
    return read_txt(source_path)


def save_from_table(target_format: str, target_path: Path, table: TableData) -> None:
    if target_format == "json":
        write_json(target_path, collapse_grouped_rows(table))
        return
    if target_format == "csv":
        write_csv(target_path, table)
        return
    write_txt(target_path, table)


def convert(source_format: str, target_format: str, source_path: Path, target_path: Path) -> None:
    if source_format == target_format:
        raise ValueError("Исходный и целевой форматы должны отличаться.")

    table = load_as_table(source_format, source_path)
    save_from_table(target_format, target_path, table)

    logging.info(
        "Конвертация завершена: %s (%s) -> %s (%s), строк таблицы: %s",
        source_path,
        source_format,
        target_path,
        target_format,
        len(table.rows),
    )


def main() -> None:
    try:
        args = parse_args()
        source_format, target_format, source_path, target_path = resolve_parameters(args)
        convert(source_format, target_format, source_path, target_path)
        print(
            "Конвертация успешно завершена. "
            f"Результат сохранён в '{target_path}'. Лог: '{LOG_PATH.name}'."
        )
    except (FileNotFoundError, OSError, ValueError) as error:
        logging.error("Ошибка конвертации: %s", error)
        print(f"Ошибка: {error}")


if __name__ == "__main__":
    main()
