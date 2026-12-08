# твой год с AI

версия 0.4.0.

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

![борд из 14 карточек Миры · пример · выдуманный человек](docs/board.jpg)

## что внутри

В 14 карточках – число года, ритм недели и рабочие счётчики. В финале – архетип и итоговая картинка. По желанию добавь [эпизоды года](references/story.md). На компьютере кнопка «борд» показывает все карточки сразу. На телефоне листай свайпом.

## покажи свой

Открой «лист», выбери четыре карточки в наборе и скопируй коллаж в комментарий. Там же можно сохранить одну карточку, ZIP или весь борд в PNG.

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
| `--tone` | `warm`, `dry`, `roast`. |
| `--lang en` | Английский интерфейс. |
| `--no-brand` | Убирает подписи AI Mindset с карточек. |

## приватность

Логи читаются на твоём компьютере, дека открывается офлайн. В отчёт идут счётчики и технические названия. Проекты по умолчанию подписаны псевдонимами. Дополнительные счётчики профиля содержат только числа. Проверь картинки перед публикацией.

[собери свой Wrapped](https://wrapped.lab.aimindset.org/make/) · [лицензия MIT](LICENSE) · [сторонние материалы](THIRD_PARTY.md)
