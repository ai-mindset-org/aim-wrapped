# твой год с AI

версия 0.5.0.

skill от AI Mindset (автор alex p): собирает деку про твой год из логов Claude Code и Codex на твоём компьютере. Данные с компьютера не уходят.

Живой пример – [наш Wrapped 2026](https://go.aimindset.org/gh-aim-wrapped-demo), три выдуманных профиля – в [гиде](https://wrapped.lab.aimindset.org/make/?utm_source=github&utm_medium=readme&utm_campaign=wrapped-2026&utm_content=guide).

Выбери профиль и вставь одну строку в Claude Code или Codex.

**разработчик** · зелёный терминал

```
установи skill из https://github.com/ai-mindset-org/aim-wrapped в мою папку skills и собери мой Wrapped за 2026 год, профиль dev
```

**маркетолог** · светлый AI Native с голубыми плашками и кубами

```
установи skill из https://github.com/ai-mindset-org/aim-wrapped в мою папку skills и собери мой Wrapped за 2026 год, профиль marketing
```

**основатель** · чёрный AI Mindset с крупным гротеском и тонкими линейками

```
установи skill из https://github.com/ai-mindset-org/aim-wrapped в мою папку skills и собери мой Wrapped за 2026 год, профиль founder
```

| Мира Вельт · разработчик | Лев Речин · маркетолог | Тая Норд · основатель |
| --- | --- | --- |
| ![Мира Вельт · пример · выдуманный человек](docs/mira-01.jpg) | ![Лев Речин · пример · выдуманный человек](docs/lev-01.jpg) | ![Тая Норд · пример · выдуманный человек](docs/taya-01.jpg) |

![борд Миры · пример · выдуманный человек](docs/board.jpg)

## что внутри

В деке – число года, рабочие счётчики, архетип с основаниями и итоговая картинка. Состав карточек зависит от профиля и данных. По желанию добавь [эпизоды года](references/story.md). На компьютере кнопка «борд» показывает все карточки сразу. На телефоне листай свайпом.

- **dev** – доли вызовов в «ДНК инструментов», топ путей по записанным правкам и сетка запросов по дням и часам.
- **marketing** – воронка «тексты → кампании → каналы», текстов на кампанию и карта запросов к AI по месяцам. Воронка показывает объём на каждом этапе, без расчёта конверсии.
- **founder** – журнал решений, решений на встречу и отдельная карточка для выбранного решения года. Записи в журнал и подпись решения можно добавить по [инструкции к профилю](SKILL.md#профили).

Идеи подсмотрены у [Code Wrapped](https://github.com/cipher982/code-wrapped) (ДНК инструментов и архетипы), [Claude Code Wrapped Skill](https://github.com/natedemoss/Claude-Code-Wrapped-Skill) (топ файлов), [2025 Compiled](https://github.com/miguelrios/2025-compiled) (тёплый и ироничный тон) и [Vibe Coding Wrapped](https://github.com/zyf2007/vibe-coding-wrapped) (режим приватности).

## покажи свой

Открой «лист», выбери до четырёх карточек в наборе и скопируй коллаж в комментарий. Там же можно сохранить одну карточку, ZIP или весь борд в PNG.

![набор из четырёх карточек](docs/05-set.jpg)

## ручная установка

Запусти команду для своего ассистента, затем перейди в каталог клона. Нужны Git, Python 3.10+ и браузер. Для сжатых архивов Codex нужен `zstd`.

| ассистент | команда |
| --- | --- |
| Claude Code | `git clone https://github.com/ai-mindset-org/aim-wrapped ~/.claude/skills/aim-wrapped` |
| Codex | `git clone https://github.com/ai-mindset-org/aim-wrapped ~/.agents/skills/aim-wrapped` |

```bash
python3 scripts/collect.py --since 2026-01-01 --until 2026-12-31 --name "Твой ник" -o out/wrapped.json
python3 scripts/build.py out/wrapped.json --profile dev -o out/wrapped.html
```

Открой `out/wrapped.html` в браузере. Для выдуманного примера запусти `python3 scripts/build.py --demo --profile dev -o out/demo.html`.

## флаги сборки

| флаг | значения |
| --- | --- |
| `--profile` | `dev` → `terminal`, `marketing` → `native`, `founder` → `classic`. От профиля зависят первые карточки и набор архетипов. |
| `--style` | `native` – Manrope, голубые плашки и кубы. `classic` – Golos UI, кость на чёрном и красная отметка. Также доступны `aim`, `terminal`, `blue`, `paper`. Явный стиль имеет приоритет. Без профиля и стиля используется `aim`. |
| `--theme` | Прежний флаг. `dark` соответствует `aim`, `paper` соответствует `paper`. |
| `--accent '#8B6EE8'` | Цвет акцента в HEX. В стилях `aim` и `paper` по умолчанию подбирается по имени. |
| `--tone` | `warm` по умолчанию, `roast` с лёгким подколом. Подписи меняются, показатели и архетип остаются прежними. Прежний `dry` тоже доступен. |
| `--lang en` | Английский интерфейс. |
| `--no-brand` | Убирает подписи AI Mindset с карточек. |

## приватность

Логи читаются на твоём компьютере, дека открывается офлайн. В отчёт идут счётчики и технические названия. По умолчанию проекты и файлы подписаны псевдонимами. С `collect.py --names` в отчёт также попадают названия проектов и относительные пути файлов. PNG по умолчанию использует псевдонимы, а подписи решений остаются в локальной деке. Проверь картинки перед публикацией.

[собери свой Wrapped](https://wrapped.lab.aimindset.org/make/) · [лицензия MIT](LICENSE) · [сторонние материалы](THIRD_PARTY.md)
