# Твой год с AI

AI Mindset Wrapped собирает из локальных журналов Claude Code и Codex 14 карточек. Ты увидишь, в какие часы чаще всего возвращался к работе, какой проект открывал снова и что изменилось к концу года. Ассистент может добавить несколько эпизодов из твоих заметок и памяти.

| Обложка Миры | Ритм недели | Архетип года |
| --- | --- | --- |
| ![Мира Вельт, вымышленный пример в тёмной теме](docs/01.jpg) | ![Запросы Миры по дням недели и часам](docs/02.jpg) | ![Архетип Миры и три факта из её статистики](docs/03.jpg) |

Мира и Лев – два выдуманных человека. Их деки собраны по выдуманным логам. У Миры тёмная дека, [у Льва – светлая](docs/lev-01.jpg).

## Самый короткий путь

Вставь этот запрос в Claude Code или Codex.

```
Установи skill из https://github.com/ai-mindset-org/aim-wrapped в мою папку skills и собери мой wrapped за 2026 год
```

Открой готовый HTML двойным кликом. Листай свайпом, тапом по краям или стрелками. В «Листе» выбери карточки и сохрани PNG 9:16, 1:1 или ZIP. Итоговая карточка умеет открыть системное меню «Поделиться», когда браузер поддерживает передачу картинок.

## Покажи свой

Открой «Лист» → «Набор» и выбери четыре карточки.

Скопируй коллаж и вставь в комментарий под постом или отправь другу.

![Набор из четырёх карточек](docs/05-set.jpg)

## Установка вручную

Нужны Git, Python 3.10+ и браузер. Для сжатых архивов Codex понадобится системный `zstd`.

**Claude Code**

```bash
git clone https://github.com/ai-mindset-org/aim-wrapped ~/.claude/skills/aim-wrapped
```

**Codex**

```bash
git clone https://github.com/ai-mindset-org/aim-wrapped ~/.agents/skills/aim-wrapped
```

Запусти команды из каталога клона, чтобы собрать свою деку или вымышленный пример.

```bash
python3 scripts/collect.py --dry-run --since 2026-01-01 --until 2026-12-31
python3 scripts/collect.py --name "Твой ник" --since 2026-01-01 --until 2026-12-31 -o out/wrapped.json
python3 scripts/build.py out/wrapped.json --theme paper --accent '#AF5633' --tone dry -o out/wrapped.html
python3 scripts/build.py --demo -o out/demo.html
```

Тема по умолчанию тёмная. Акцент подбирается по имени. Доступны тёплый (`warm`), сухой (`dry`) и слегка ироничный (`roast`) тоны. `--no-brand` убирает подпись с карточек. Для личной истории передай `out/story.json` вторым аргументом сборщику. [Формат истории](references/story.md).

## Приватность

- Журналы читаются на твоём компьютере. HTML открывается офлайн.
- По умолчанию сохраняются счётчики, технические названия и псевдонимы проектов. `--names` и `--phrases` включаются отдельно.
- Итоговый PNG содержит имя, архетип и два числа. Остальные карточки для публикации выбираешь сам.

[Гид по сборке своего Wrapped](https://wrapped.lab.aimindset.org/make/?utm_source=github&utm_medium=readme&utm_campaign=wrapped-2026&utm_content=guide) · [Командный Wrapped AI Mindset](https://wrapped.lab.aimindset.org/?utm_source=website&utm_medium=article&utm_campaign=wrapped-2026&utm_content=github-aim-wrapped)

## Вдохновлено

- [ai-wrapped Даниила Трабуна](https://github.com/danieltrbn/trabun-skills/tree/main/skills/ai-wrapped) – Memory Mode и выбор карточек в двух форматах.
- [claude-wrapped Нейта Херка](https://github.com/nateherkai/claude-wrapped) – архетип по нескольким признакам.
- [Granola Crunched](https://www.granola.ai/crunched) – эпизоды из рабочего года.

## AI Mindset

- [AI Mindset и лаборатории](https://aimindset.org/?utm_source=website&utm_medium=article&utm_campaign=wrapped-2026&utm_content=github-aim-wrapped)
- [Конференция «/рефлексия», 15 декабря](https://reflection-conference.lab.aimindset.org/?utm_source=website&utm_medium=article&utm_campaign=wrapped-2026&utm_content=github-aim-wrapped)
- [Мини-лаба «Мой 2026 {итоги}», с 19 декабря](https://my-2026.lab.aimindset.org/?utm_source=website&utm_medium=article&utm_campaign=wrapped-2026&utm_content=github-aim-wrapped)
- [Канал AI Mindset](https://t.me/ai_mind_set)

[MIT](LICENSE) · [Сторонние материалы](THIRD_PARTY.md) · [Лицензия JetBrains Mono](assets/fonts/JetBrainsMono-OFL.txt)
