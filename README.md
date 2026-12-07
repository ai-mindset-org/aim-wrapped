# AI Mindset Wrapped

Твой год с AI в одной офлайн-деке. AI Mindset Wrapped считает работу по доступным локальным логам Claude Code и Codex. Ассистент может дополнить цифры историей из памяти и текущего проекта. Дека листается тапом, рисует графики из знаков и звучит. В «Листе» можно выбрать карточки 9:16 и сохранить PNG 1080 × 1920 или ZIP.

| Обложка | Год по месяцам | Архетип |
| --- | --- | --- |
| ![Обложка AI Mindset Wrapped](docs/01.jpg) | ![Месяцы в AI Mindset Wrapped](docs/02.jpg) | ![Архетип AI Mindset Wrapped](docs/03.jpg) |

## Самый короткий путь

Вставь в Claude Code или Codex одну строку:

```
Установи skill из https://github.com/ai-mindset-org/aim-wrapped в мою папку skills и собери мой wrapped за 2026 год
```

Пример готовой деки: [итоги года AI Mindset](https://wrapped.lab.aimindset.org/?utm_source=website&utm_medium=article&utm_campaign=wrapped-2026&utm_content=github-aim-wrapped).

## Установка

Нужны Git, Python 3.10+ и браузер. Системный `zstd` нужен для чтения сжатых архивов Codex, если такие есть.

**Claude Code**

```bash
git clone https://github.com/ai-mindset-org/aim-wrapped ~/.claude/skills/aim-wrapped
```

**Codex**

```bash
mkdir -p ~/.agents/skills
git clone https://github.com/ai-mindset-org/aim-wrapped ~/.agents/skills/aim-wrapped
```

## Запуск

В Claude Code или Codex напиши «сделай wrapped». Для ручного запуска из корня клона:

```bash
python3 scripts/collect.py -o out/wrapped.json
python3 scripts/build.py out/wrapped.json -o out/wrapped.html
```

Если ассистент собрал историю, передай `out/story.json` вторым аргументом сборщика. [Формат истории](references/story.md).

```bash
python3 scripts/build.py --demo -o out/demo.html
```

Открой HTML двойным кликом. Тап по карточке и стрелки листают деку. «Лист» открывает загрузку PNG и ZIP. Если выгрузка в Safari не сработала, открой HTML в Chrome. Для другого периода укажи `--since YYYY-MM-DD --until YYYY-MM-DD`. У сборщика есть `--lang en`, `--accent "#D92027"` и `--links ""` для отключения подписи на карточках.

## Покрытие и приватность

Скрипты работают локально. В `wrapped.json` попадают агрегаты, имена рабочих папок и названия инструментов. Тексты разговоров, содержимое файлов, полные пути и суммы расходов остаются в источниках. История Claude Code может сохранить запрос после удаления расшифровки. Такие записи пополняют счётчики запросов, а статистика ответов и инструментов берётся из сохранившихся расшифровок.

Временные метрики используют местное время. Активные часы оценены по интервалам до 10 минут между соседними событиями одной сессии, с объединением накладывающихся интервалов. Статистика файлов опирается на зафиксированные операции записи и правки. Секция «Покрытие» показывает даты, прочитанные файлы и пробелы.

Персональный HTML содержит имена проектов из агрегатов. Для публикации выбирай PNG или ZIP и проверь карточки перед отправкой. В стандартной выгрузке имена приватных проектов скрыты. Раскрытие включается в «Листе», а содержимое авторских карточек стоит проверить отдельно.

## Вдохновлено

- [Granola Crunched](https://www.granola.ai/crunched)
- [ai-wrapped Даниила Трабуна](https://github.com/danieltrbn/trabun-skills/tree/main/skills/ai-wrapped)
- [claude-wrapped Nate Herk](https://github.com/nateherkai/claude-wrapped)

## AI Mindset

- [AI Mindset и лаборатории](https://aimindset.org/?utm_source=website&utm_medium=article&utm_campaign=wrapped-2026&utm_content=github-aim-wrapped)
- [Конференция «/рефлексия», 15 декабря](https://reflection-conference.lab.aimindset.org/?utm_source=website&utm_medium=article&utm_campaign=wrapped-2026&utm_content=github-aim-wrapped)
- [Мини-лаба «Мой 2026 {итоги}», с 19 декабря](https://my-2026.lab.aimindset.org/?utm_source=website&utm_medium=article&utm_campaign=wrapped-2026&utm_content=github-aim-wrapped)
- [Канал AI Mindset](https://t.me/ai_mind_set)

Код под [MIT](LICENSE). Шрифт JetBrains Mono под [SIL Open Font License](assets/fonts/JetBrainsMono-OFL.txt).
