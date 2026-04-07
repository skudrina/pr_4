from collections import Counter
from pathlib import Path
import re

WORD_PATTERN = re.compile(r"[0-9A-Za-zА-Яа-яЁё]+")


def read_text_file(file_path: Path) -> str:
    try:
        return file_path.read_text(encoding="utf-8")
    except FileNotFoundError as error:
        raise FileNotFoundError(f"Файл '{file_path}' не найден.") from error
    except OSError as error:
        raise OSError(f"Не удалось прочитать файл '{file_path}': {error}") from error


def analyze_text(text: str) -> dict[str, object]:
    words = [match.group(0).lower() for match in WORD_PATTERN.finditer(text)]
    frequencies = Counter(words)
    sorted_frequencies = sorted(frequencies.items(), key=lambda item: (-item[1], item[0]))

    return {
        "line_count": len(text.splitlines()),
        "word_count": len(words),
        "char_count": len(text),
        "frequencies": sorted_frequencies,
        "top_words": sorted_frequencies[:5],
    }


def build_report(analysis: dict[str, object], source_path: Path) -> str:
    lines = [
        f"Отчёт по файлу: {source_path.name}",
        "",
        f"Количество строк: {analysis['line_count']}",
        f"Количество слов: {analysis['word_count']}",
        f"Количество символов: {analysis['char_count']}",
        "",
        "Топ-5 самых частых слов:",
    ]

    top_words = analysis["top_words"]
    if top_words:
        for word, count in top_words:
            lines.append(f"{word}: {count}")
    else:
        lines.append("Слова не найдены.")

    lines.append("")
    lines.append("Частота всех слов:")

    frequencies = analysis["frequencies"]
    if frequencies:
        for word, count in frequencies:
            lines.append(f"{word}: {count}")
    else:
        lines.append("Слова не найдены.")

    return "\n".join(lines) + "\n"


def write_report(report_path: Path, report_text: str) -> None:
    try:
        report_path.write_text(report_text, encoding="utf-8")
    except OSError as error:
        raise OSError(f"Не удалось записать отчёт '{report_path}': {error}") from error


def print_summary(analysis: dict[str, object], report_path: Path) -> None:
    print(f"Строк: {analysis['line_count']}")
    print(f"Слов: {analysis['word_count']}")
    print(f"Символов: {analysis['char_count']}")
    print("Топ-5 слов:")

    top_words = analysis["top_words"]
    if top_words:
        for word, count in top_words:
            print(f"  {word}: {count}")
    else:
        print("  Слова не найдены.")

    print(f"\nОтчёт сохранён в: {report_path}")


def main() -> None:
    source_path = Path(__file__).with_name("sample_text.txt")
    report_path = Path(__file__).with_name("analysis_report.txt")

    try:
        text = read_text_file(source_path)
        analysis = analyze_text(text)
        report_text = build_report(analysis, source_path)
        write_report(report_path, report_text)
        print_summary(analysis, report_path)
    except (FileNotFoundError, OSError) as error:
        print(f"Ошибка: {error}")


if __name__ == "__main__":
    main()
