#!/usr/bin/env python3
"""CLI-трекер обучения: фиксирует прогресс по уровням курса в текстовый файл.

Команды:
    start <уровень> <итерация>            — зафиксировать начало изучения
    add <уровень> <итерация> <статус>     — зафиксировать итог изучения
    list                                  — показать прогресс по всем уровням

Статусы (фиксированные формулировки): успешно, не успешно, в процессе.
"""

import sys
from datetime import datetime
from pathlib import Path

LOG_FILE = Path("learning_log.txt")
SEP = "|"
DT_FORMAT = "%d.%m.%Y %H:%M"
DT_STORAGE = "%Y-%m-%dT%H:%M:%S"

# Программа обучения: номер уровня -> название (источник — ROADMAP.md)
LEVELS = {
    0: "Разминка: базовое владение TUI",
    1: "Промпты — главный навык",
    2: "Контекст: AGENTS.md, @-файлы, вложения",
    3: "Агенты и права",
    4: "Свои команды (slash commands)",
    5: "Скиллы",
    6: "Инструменты и MCP",
    7: "Автоматизация среды",
    8: "Продвинутое: плагины и SDK",
}

STATUS_DONE = "успешно"
STATUS_FAILED = "не успешно"
STATUS_IN_PROGRESS = "в процессе"
VALID_STATUSES = (STATUS_DONE, STATUS_FAILED, STATUS_IN_PROGRESS)

MSG_NO_INFO = "Недостаточно информации об уровне курса."


def load_records():
    """Читает записи из файла. Возвращает список словарей, [] если файла нет."""
    if not LOG_FILE.exists():
        return []
    records = []
    for line in LOG_FILE.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split(SEP)
        # формат: уровень | итерация | начало | конец | длительность | статус
        if len(parts) != 6:
            continue
        records.append({
            "level": int(parts[0]),
            "iteration": int(parts[1]),
            "start": datetime.strptime(parts[2], DT_STORAGE),
            "end": datetime.strptime(parts[3], DT_STORAGE) if parts[3] else None,
            "duration": float(parts[4]) if parts[4] else None,
            "status": parts[5],
        })
    return records


def save_records(records):
    lines = [
        SEP.join([
            str(r["level"]),
            str(r["iteration"]),
            r["start"].strftime(DT_STORAGE),
            r["end"].strftime(DT_STORAGE) if r["end"] else "",
            f"{r['duration']:.1f}" if r["duration"] is not None else "",
            r["status"],
        ])
        for r in records
    ]
    LOG_FILE.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def parse_level(raw):
    """Проверяет номер уровня: целое число из программы обучения."""
    try:
        level = int(raw)
    except ValueError:
        print(f"Ошибка: номер уровня должен быть целым числом, получено: «{raw}».")
        sys.exit(1)
    if level not in LEVELS:
        print(f"Ошибка: уровня {level} нет в программе обучения (доступны 0–8).")
        sys.exit(1)
    return level


def parse_iteration(raw):
    """Проверяет номер итерации: положительное целое число."""
    try:
        iteration = int(raw)
    except ValueError:
        print(f"Ошибка: номер итерации должен быть целым числом, получено: «{raw}».")
        sys.exit(1)
    if iteration < 1:
        print(f"Ошибка: номер итерации должен быть не меньше 1, получено: {iteration}.")
        sys.exit(1)
    return iteration


def parse_status(raw):
    """Проверяет статус по фиксированному списку формулировок."""
    if raw not in VALID_STATUSES:
        print(f"Ошибка: неизвестный статус «{raw}».")
        print(f"Допустимые статусы: {', '.join(VALID_STATUSES)}.")
        sys.exit(1)
    return raw


def format_duration(minutes):
    total = round(minutes)
    if total < 60:
        return f"{total} мин"
    return f"{total // 60} ч {total % 60} мин"


def cmd_start(args):
    if len(args) < 2:
        print(MSG_NO_INFO)
        print("Использование: start <уровень> <итерация>")
        sys.exit(1)
    level = parse_level(args[0])
    iteration = parse_iteration(args[1])
    records = load_records()

    for r in records:
        if r["level"] == level and r["iteration"] == iteration and r["end"] is None:
            print(f"Ошибка: уровень {level}, итерация {iteration} уже изучается")
            print(f"(начато {r['start'].strftime(DT_FORMAT)}).")
            sys.exit(1)

    now = datetime.now()
    records.append({
        "level": level,
        "iteration": iteration,
        "start": now,
        "end": None,
        "duration": None,
        "status": STATUS_IN_PROGRESS,
    })
    save_records(records)
    print(f"Начато изучение: уровень {level} («{LEVELS[level]}»), итерация {iteration}.")
    print(f"Дата и время начала: {now.strftime(DT_FORMAT)}.")


def cmd_add(args):
    if len(args) < 3:
        print(MSG_NO_INFO)
        print("Использование: add <уровень> <итерация> <статус>")
        print(f"Допустимые статусы: {', '.join(VALID_STATUSES)}.")
        sys.exit(1)
    level = parse_level(args[0])
    iteration = parse_iteration(args[1])
    # статус может состоять из нескольких слов («не успешно») — склеиваем хвост
    status = parse_status(" ".join(args[2:]))
    records = load_records()
    now = datetime.now()

    # ищем открытую запись этого уровня и итерации
    for r in reversed(records):
        if r["level"] == level and r["iteration"] == iteration and r["end"] is None:
            r["end"] = now
            r["duration"] = (now - r["start"]).total_seconds() / 60
            r["status"] = status
            save_records(records)
            print(f"Записано: уровень {level} («{LEVELS[level]}»), итерация {iteration}.")
            print(f"Начало: {r['start'].strftime(DT_FORMAT)}, окончание: {now.strftime(DT_FORMAT)}.")
            print(f"Время изучения: {format_duration(r['duration'])}, статус: {status}.")
            return

    # открытой записи нет — начинаем и сразу завершаем
    records.append({
        "level": level,
        "iteration": iteration,
        "start": now,
        "end": now,
        "duration": 0.0,
        "status": status,
    })
    save_records(records)
    print(f"Записано: уровень {level} («{LEVELS[level]}»), итерация {iteration}.")
    print("Открытой записи не было — время начала и окончания совпадают (сейчас).")
    print(f"Статус: {status}. Запустите start перед изучением, чтобы фиксировать время.")


def cmd_list(args):
    records = load_records()
    if args:
        print(MSG_NO_INFO)
        print("Использование: list (без аргументов)")
        sys.exit(1)

    print("Программа обучения:")
    latest = {}
    for r in records:
        latest[r["level"]] = r  # последняя запись по уровню

    for level, title in LEVELS.items():
        r = latest.get(level)
        if r is None:
            print(f"  Уровень {level}. {title} — не изучался")
            continue
        parts = [f"  Уровень {level}. {title}"]
        parts.append(f"дата и время: {r['start'].strftime(DT_FORMAT)}")
        if r["status"] == STATUS_DONE and r["duration"] is not None:
            parts.append(f"время изучения: {format_duration(r['duration'])} (зачёт)")
        parts.append(f"статус: {r['status']}")
        print(" · ".join(parts))

    # суммарное время: только зачтённые уровни (последняя запись каждого уровня)
    total_minutes = sum(
        r["duration"]
        for r in latest.values()
        if r["status"] == STATUS_DONE and r["duration"] is not None
    )
    print(f"Всего изучено: {format_duration(total_minutes)}.")


COMMANDS = {
    "start": cmd_start,
    "add": cmd_add,
    "list": cmd_list,
}


def main():
    if len(sys.argv) < 2:
        print(MSG_NO_INFO)
        print(f"Использование: tracker.py <{'|'.join(COMMANDS)}> [аргументы]")
        sys.exit(1)
    command = sys.argv[1]
    if command not in COMMANDS:
        print(f"Ошибка: неизвестная команда «{command}».")
        print(f"Доступные команды: {', '.join(COMMANDS)}.")
        sys.exit(1)
    COMMANDS[command](sys.argv[2:])


if __name__ == "__main__":
    main()
