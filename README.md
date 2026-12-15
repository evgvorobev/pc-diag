# pc-diag

> Портативная диагностика Windows за минуту: здоровье дисков (SMART),
> Event Log, сеть, службы, топ процессов — в одном отчёте, где написано,
> **что не так и что с этим делать**. Без установки, без интернета,
> **read-only** — ничего не меняет в системе.

[![Website](https://img.shields.io/badge/site-pc--diag.ru-6daa45)](https://pc-diag.ru/)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-lightgrey)]()
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Tests](https://github.com/progerman666/pc-diag/actions/workflows/tests.yml/badge.svg)](https://github.com/progerman666/pc-diag/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/progerman666/pc-diag)](https://github.com/progerman666/pc-diag/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/progerman666/pc-diag/total)](https://github.com/progerman666/pc-diag/releases)

![pc-diag — превью](docs/social-preview.png)

**[Скачать](https://github.com/progerman666/pc-diag/releases/latest)** ·
**[Сайт](https://pc-diag.ru/)** ·
**[Все релизы](https://github.com/progerman666/pc-diag/releases)**

---

## Задача

Когда компьютер «тормозит» или «что-то не так», штатные средства Windows
показывают либо слишком мало (Диспетчер задач), либо слишком много
(Event Viewer, WMI, `smartctl` по отдельности). `pc-diag` собирает всё
в один отчёт за 30–60 секунд и сразу говорит, **что не так и что делать**.

Вместо «посмотрите в CrystalDiskInfo, потом в Event Viewer, потом в
Диспетчере задач» вы получаете:

```text
🟡 [СРЕДНИЙ] SSD ADATA SU650NS38 изношен на 66%
    Осталось 34% ресурса записи.
    → Сделайте бэкап важных данных. Следите за Wear раз в месяц.
```

`pc-diag` — не «ещё один cleaner». Это диагностический инструмент,
который **сначала смотрит, потом объясняет и только потом предлагает
исправить** — с подтверждением и логом каждого действия.

Инструмент вырос из выездной практики: компьютеры приходится
диагностировать на месте, где нет ни интернета, ни установленных утилит,
поэтому приложение поставляется одним архивом и работает офлайн.

---

## Что умеет

### Диагностика (read-only, ничего не меняет)

- **Система**: ОС, версия Python, физические/логические ядра CPU,
  объём RAM, uptime.
- **Нагрузка в реальном времени**: CPU, RAM, swap, топ процессов
  по CPU и по RAM (с нормализацией как в Диспетчере задач).
- **Диски**: заполнение, ФС, свободное место с визуальной шкалой.
- **SMART**: `HealthStatus`, `PredictFailure`, температура, износ SSD
  (`Wear`), наработка (`PowerOnHours`), некорректируемые ошибки
  чтения/записи. Fallback на `smartctl`, если WMI не отдаёт счётчики.
- **Сеть**: интерфейс, шлюз, DNS, пинг до шлюза и `8.8.8.8`
  (потери, RTT).
- **Автозагрузка**: имя, команда, локация, пользователь.
- **Службы**: авто-службы в состоянии не `Running` — со списком
  триггер-старт служб, чтобы не пугать `gpsvc`/`sppsvc`/`StiSvc`.
- **Event Log**: ошибки и `Critical` из System-лога за 24 часа,
  с русскими названиями уровней.
- **Размеры папок**: топ-20 в профиле пользователя (только с флагом
  `--slow` — может занять 1–3 минуты).

### Анализ

- **15+ детерминированных правил**: RAM/CPU, заполнение дисков,
  износ SSD, потеря пакетов, ошибки в журнале, раздутая автозагрузка,
  крупные папки. Правила — чистые функции от `dict`, покрыты тестами
  (`tests/test_rules.py`).
- **LLM-объяснение (опционально)**: локальная Ollama
  (`qwen2.5:3b` / `7b`) или облачный Claude. Модель **не выполняет**
  действий — только объясняет находки человеческим языком.

### Очистка (fixer, только из исходников)

- `clean_temp`, `clean_recycle`, `disable_startup`, `docker_prune`.
- Цикл: dry-run → подтверждение → бэкап → запись в `fixer_log.jsonl`.
- В готовую `.exe`-сборку fixer не попадает — см. «Безопасность».

---

## Стек

| Слой | Что используется |
|---|---|
| Сбор данных | `psutil`, WMI/PowerShell (`Get-PhysicalDisk`, `Get-StorageReliabilityCounter`), `smartctl` (fallback), `ping`, чтение реестра и Event Log |
| Правила и отчёт | чистый Python: `diag/rules.py` → `diag/report.py` |
| LLM (опционально) | Ollama (`qwen2.5:3b` / `7b`) или Anthropic API (`requests`, `anthropic`) |
| GUI | `customtkinter` + `Pillow` |
| Упаковка | PyInstaller (`--onedir`), Inno Setup |
| CI/CD | GitHub Actions: тесты на push/PR — `.github/workflows/tests.yml`; сборка и публикация релиза по тегу `v*` — `release.yml` |
| Тесты | `pytest` — 66 тестов на правила |

---

## Пример вывода

Так выглядит отчёт `pc-diag-cli.exe --no-llm` (в окне то же самое, только
с подсветкой и кнопками):

```text
================================================================
  DIAGNOSTICS: DESKTOP-SFNMU9R
================================================================
  OS:        Windows 10 (AMD64)
  Python:    3.11.9
  CPU:       4 phys / 4 log
  RAM:       15.9 GB, used 63.2%
  CPU load:  91.1%
  Swap:      20.8%
  Uptime:    4.2 h

-- Disks --
  C:\  96.1% [███████████████████░]  106.4/110.8 GB  (NTFS)
  D:\  91.9% [██████████████████░░]  101.7/110.7 GB  (NTFS)

-- Disk Health (SMART) --
  [0] ADATA SU650                    🟢 Healthy  (T=45C, Wear=0%, POH=20762h)
  [1] ADATA SU650NS38                🟢 Healthy  (T=39C, Wear=66%, POH=17290h)

-- Top RAM --
  MemCompression                  731.0 MB  (PID 2584)
  Code.exe                        659.5 MB  (PID 9464)

-- Network --
  Interface: Ethernet
  Gateway:   192.168.0.1
  DNS:       8.8.8.8, 8.8.4.4
  Ping 192.168.0.1     4/4 (0.0% loss, 0 ms)

-- Found Problems --

  [HIGH] CPU load is 90%+
     Current load: 91.1%.
     -> Check top_cpu.

  [HIGH] Disk C:\ is almost full
     96.1% (106.4/110.8 GB).
     -> Free up space: temp files, large folders, recycle bin.

  [MEDIUM] SSD ADATA SU650NS38 is 66% worn out
     34% write resource left.
     -> Back up your data. Monitor Wear monthly.
```

---

## Быстрый старт

### Вариант 1: Portable (без установки, рекомендуется для выездов)

1. Скачайте `pc-diag-win64-portable.zip` из
   [Releases](https://github.com/progerman666/pc-diag/releases/latest).
2. Распакуйте **всю папку** — рядом должны лежать `pc-diag.exe`,
   `pc-diag-cli.exe` и папка `_internal`.
3. Запустите `pc-diag.exe` — откроется окно, диагностика начнётся сама.

Ничего не устанавливается в систему. Права администратора не обязательны,
но без них часть SMART-данных (износ, температура) может быть недоступна —
в окне есть кнопка «Запустить как администратор». Размер распакованной
папки — ~30 МБ.

### Вариант 2: Установщик

1. Скачайте `pc-diag-setup.exe` из
   [Releases](https://github.com/progerman666/pc-diag/releases/latest).
2. Запустите, пройдите мастер установки (потребуются права администратора).
3. Запустите из меню «Пуск» или с рабочего стола.

Устанавливается в `C:\Program Files\pc-diag`, создаёт ярлыки и запись
в «Установка и удаление программ» с деинсталлятором.

### Вариант 3: Из исходников (для разработки)

**Требования:** Windows 10/11 x64, Python 3.11+.

```powershell
git clone https://github.com/progerman666/pc-diag.git
cd pc-diag
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python -m diag --no-llm
```

Работает без интернета, без API-ключей и без Ollama — LLM опциональна.

**Опционально: локальная LLM (Ollama).** Установите
[Ollama](https://ollama.com/), скачайте модель и укажите её в `.env`:

```powershell
ollama pull qwen2.5:3b     # ~2 ГБ, быстрее
# или
ollama pull qwen2.5:7b     # ~4.7 ГБ, качественнее
```

```dotenv
LLM_BACKEND=ollama
OLLAMA_MODEL=qwen2.5:3b
```

**Опционально: smartmontools.** Если запускаете из исходников (не из
готовой сборки) и WMI не отдаёт `Wear`/`Temperature` для вашего диска —
поставьте `winget install smartmontools.smartmontools`. `pc-diag`
использует `smartctl` как fallback. В готовой сборке `smartctl.exe` уже
встроен.

---

## Использование

### Диагностика — окно (рекомендуется)

Запустите `pc-diag.exe`. Откроется окно:

- вкладка **«Диагностика»** — стартует автоматически, показывает сводку
  (🔴 критичных / 🟡 средних / 🟢 мелочей), полный отчёт и кнопку
  «Сохранить отчёт» (по умолчанию — в «Документы»);
- вкладка **«Очистка»** — безопасные действия (TEMP, корзина, кэш pip,
  эскизы Windows, кэш VSCode): сначала «Проверить» → видно, сколько
  освободится, потом «Очистить» с подтверждением.

### Диагностика — консоль (`pc-diag-cli.exe` или `python -m diag`)

| Команда | Что делает |
|---|---|
| `pc-diag-cli.exe --no-llm` | быстро: без LLM и без сканирования папок |
| `pc-diag-cli.exe --slow` | + размеры папок (медленнее на 30–60 с) |
| `pc-diag-cli.exe` | + LLM-объяснение (если настроен `.env`) |
| `pc-diag-cli.exe --json report.json` | сохранить полный отчёт в JSON |

### Fixer — очистка из консоли (только из исходников)

Каждое действие проходит цикл: dry-run → подтверждение → бэкап → лог.

```powershell
python -m diag.fixer --list                              # список действий
python -m diag.fixer clean_temp                          # dry-run (ничего не удалит)
python -m diag.fixer clean_temp --apply                  # применить (спросит y/N)
python -m diag.fixer clean_recycle --apply
python -m diag.fixer disable_startup --name OneDrive     # dry-run
python -m diag.fixer disable_startup --name OneDrive --apply
python -m diag.fixer --log                               # история действий
```

Доступные действия: `clean_temp` (%TEMP% и `C:\Windows\Temp`),
`clean_recycle` (корзина), `disable_startup` (только
`HKCU\...\Run`, с бэкапом в `fixer_backups/`), `docker_prune`
(`docker system prune -a`).

> В готовой `.exe`-сборке команды fixer недоступны: вместо них во
> вкладке «Очистка» окна `pc-diag.exe` есть те же безопасные действия
> (TEMP, корзина, кэш pip, эскизы, кэш VSCode). `disable_startup`
> и `docker_prune` — только из исходников.

---

## Тесты

```powershell
pip install -r requirements-dev.txt
pytest -q
```

Покрыты детерминированные правила `diag/rules.py`: пороги и граничные
значения для RAM/CPU, дисков, SMART-износа и ошибок, Event Log,
автозагрузки, сети, служб (включая фильтр триггер-старт служб) и
крупных папок. Тесты не требуют Windows API и идут на любой ОС, поэтому
в CI (`.github/workflows/tests.yml`) запускаются на `ubuntu-latest`
при каждом push и pull request.

---

## Как это устроено

```text
pc-diag/
├── diag/
│   ├── __main__.py      # CLI: python -m diag [--no-llm] [--slow] [--json]
│   ├── collectors.py    # read-only сборщики (WMI, smartctl, psutil)
│   ├── rules.py         # детерминированные правила → findings
│   ├── report.py        # форматирование отчёта
│   ├── llm.py           # Ollama / Anthropic — только объяснения
│   ├── console.py       # корректная кодировка в консоли Windows
│   ├── version.py       # версия приложения в одном месте
│   └── fixer.py         # безопасные исправления (только из исходников)
├── gui.py               # окно на customtkinter
├── tests/
│   └── test_rules.py    # pytest: пороги и граничные значения правил
├── docs/                # лендинг для GitHub Pages (pc-diag.ru)
├── bot/                 # Telegram-бот проекта
├── installer.iss        # скрипт Inno Setup
├── pc-diag.spec         # сборка PyInstaller
├── run_diag.py          # точка входа CLI для PyInstaller
├── run_gui.py           # точка входа GUI для PyInstaller
├── .github/workflows/   # tests.yml (pytest) и release.yml (сборка релиза)
├── .env.example
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

Поток данных:

```text
collectors.collect_all(skip_slow=...)
    → dict: system / load / disks / disk_health / network / services / ...
rules.check(data)
    → list[dict]: severity / title / detail / suggest
llm.explain(data, findings)                     # опционально
    → str: объяснение человеческим языком
report.print_report(data, findings, llm_text)   # или GUI
```

Ключевое разделение: **сбор данных → правила → представление**. Правила
не знают, откуда взялись данные, и не зависят от Windows API — поэтому
они тестируются обычным `pytest` без моков системы.

---

## Безопасность и осознанные решения

- **Диагностика read-only.** `collect_all()` ничего не меняет: только
  читает реестр, WMI, файлы и Event Log.
- **Готовая сборка не содержит fixer.** В portable и installer доступна
  только диагностика — исключает случайное изменение системы клиента.
- **Fixer требует явного подтверждения.** `--apply` без ответа `y`
  ничего не выполняет.
- **Бэкап перед изменением.** `disable_startup` сохраняет оригинальную
  команду в `fixer_backups/` перед удалением из реестра.
- **Белый список действий.** Fixer не выполняет произвольные команды —
  только зарегистрированные в `ACTIONS`.
- **Аудит.** Каждое действие пишется в `fixer_log.jsonl`: что
  запрашивали, что применили, сколько освободили.
- **Секреты не попадают в git.** `.env`, `dev.vars`, `report.json`,
  `fixer_log.jsonl`, `fixer_backups/` — в `.gitignore`.

---

## Сборка релиза (для разработчиков)

PyInstaller и Inno Setup. Для локальной сборки нужны
`pip install pyinstaller` и [smartmontools](https://www.smartmontools.org/)
в `C:\Program Files\smartmontools\bin\`.

```powershell
.\.venv\Scripts\pyinstaller.exe pc-diag.spec --noconfirm
```

Результат — `dist\pc-diag\` (~30 МБ): `pc-diag.exe` (GUI, без окна
консоли), `pc-diag-cli.exe` (консольный режим) и `_internal\` с общими
библиотеками и `smartctl.exe`.

Установщик: Inno Setup, скрипт `installer.iss` → `ISCC.exe installer.iss`
→ `Output\pc-diag-setup.exe`.

Перед релизом версия поднимается в трёх местах: `diag/version.py`,
`version_info.txt`, `installer.iss`. Автосборка —
`.github/workflows/release.yml`: workflow проверяет, что версия в
`diag/version.py` совпадает с тегом, собирает exe, zip и setup и
прикладывает их к релизу.

```powershell
git tag -a v1.1.4 -m "v1.1.4"
git push origin v1.1.4
```

---

## Ограничения

- **Только Windows x64.** WMI, Event Log, `Get-PhysicalDisk` —
  Windows-only API.
- **LLM не выполняет действий.** Даже при `LLM_BACKEND=ollama` модель
  только генерирует текст.
- **SMART зависит от контроллера.** Дешёвые SATA SSD (например,
  ADATA SU650) иногда не отдают `Wear`/`Temperature` через WMI — тогда
  используется `smartctl`, но и он может не увидеть диск через
  USB-адаптер.
- **Права администратора** нужны для `Get-StorageReliabilityCounter`
  и `smartctl`; без них часть SMART-полей будет пустой.
- **Не заменяет антивирус и мониторинг.** Это диагностика, не защита.
- **Ложные срабатывания антивирусов.** Свежесобранный PyInstaller `.exe`
  иногда определяется как «подозрительный» — это типично для
  диагностических утилит; можно добавить в исключения или проверить на
  VirusTotal.

---

## Roadmap

- ☑ Базовые сборщики (system, load, disks, processes)
- ☑ Сеть (шлюз, DNS, ping)
- ☑ SMART (WMI + `smartctl` fallback)
- ☑ Event Log с русскими уровнями
- ☑ Fixer: `clean_temp`, `clean_recycle`, `disable_startup`, `docker_prune`
- ☑ Локальная LLM через Ollama
- ☑ Сборка в `.exe` (PyInstaller, `--onedir`)
- ☑ Установщик (Inno Setup)
- ☑ Публичный релиз v1.0
- ☑ Лендинг на кастомном домене (pc-diag.ru)
- ☑ Тесты на правила (`pytest`, 66 кейсов) и CI на GitHub Actions
- ☐ Прогон `python -m diag --no-llm` в CI на `windows-latest`
- ☐ Windows Update: последние установленные, дата
- ☐ Драйверы с ошибками (`Get-PnpDevice -Status ERROR`)
- ☐ Температуры CPU/GPU (LibreHardwareMonitor)
- ☐ Кэши AppData (pip, VSCode, браузеры)
- ☐ История SMART (Wear растёт со временем)
- ☐ Экспорт в HTML-отчёт

---

## Лицензия

MIT — см. [LICENSE](LICENSE).

## Дисклеймер

Инструмент предоставляется «как есть». Диагностика read-only безопасна.
Fixer (доступен только из исходников) выполняет реальные изменения:
очистку temp, удаление записей автозагрузки, `docker prune`. Перед
`--apply` читайте dry-run. Автор не несёт ответственности за потерю
данных, если действие применено без бэкапа.

Готовая сборка (portable и installer) не содержит fixer — только
диагностику. Это сделано специально, чтобы исключить случайное изменение
системы клиента.
