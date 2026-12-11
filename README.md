# Твой год с AI

AI Mindset Wrapped v0.8.0 собирает личные итоги из локальных логов Claude Code и Codex. Итог – один HTML с декой, звуком и сохранением карточек в PNG. Открой файл двойным щелчком, сеть для просмотра не нужна.

Дека использует типографику, бумагу, анимацию и ветки из годовой деки AI Mindset. В трёх примерах по 15 экранов, данные вымышлены. [Годовая дека AI Mindset](https://wrapped.lab.aimindset.org/2026/)

<p>
  <a href="https://wrapped.lab.aimindset.org/examples/mira/"><img src="docs/mira-01.jpg" width="30%" alt="Мира Вельт, разработчик: обложка личной деки"></a>
  <a href="https://wrapped.lab.aimindset.org/examples/lev/"><img src="docs/lev-01.jpg" width="30%" alt="Лев Речин, маркетолог: обложка личной деки"></a>
  <a href="https://wrapped.lab.aimindset.org/examples/taya/"><img src="docs/taya-01.jpg" width="30%" alt="Тая Норд, основатель: обложка личной деки"></a>
</p>

<p><img src="docs/inside.jpg" width="92%" alt="По три экрана из каждого примера: ДНК инструментов, часы и архетип у Миры; путь от мысли до канала, крючок года и архетип у Льва; журнал решений, решение года и архетип у Таи"></p>

| Пример | Что внутри |
| --- | --- |
| [Мира · разработчик](https://wrapped.lab.aimindset.org/examples/mira/) · `out/examples/mira/index.html` | Зелёный терминал, ДНК инструментов, команды внутри ветки, файлы и форматы |
| [Лев · маркетолог](https://wrapped.lab.aimindset.org/examples/lev/) · `out/examples/lev/index.html` | Голубые плашки, мысли → тексты → кампании → каналы, карта контента, `voice.md`, крючок года |
| [Тая · основатель](https://wrapped.lab.aimindset.org/examples/taya/) · `out/examples/taya/index.html` | Кость и Signal Red, журнал решений, решения на встречу, выбранное решение года |

## Собрать свой Wrapped

Скажи Claude Code или Codex «установи skill из https://github.com/ai-mindset-org/aim-wrapped в мою папку skills и собери мой Wrapped за 2026 год». Агент спросит, кто ты по работе: разработчик, маркетолог или основатель. Профиль можно назвать сразу: добавь в конец «профиль dev», «профиль marketing» или «профиль founder».

Вручную нужны Git, Python 3.10+ и браузер. Для сжатых архивов Codex нужен `zstd`.

| Ассистент | Команда установки |
| --- | --- |
| Claude Code | `git clone https://github.com/ai-mindset-org/aim-wrapped ~/.claude/skills/aim-wrapped` |
| Codex | `git clone https://github.com/ai-mindset-org/aim-wrapped ~/.agents/skills/aim-wrapped` |

Перейди в каталог установленного скилла и выполни команды.

```bash
python3 scripts/collect.py --since 2026-01-01 --until 2026-12-31 --name "Твой ник" -o out/wrapped.json
python3 scripts/build.py out/wrapped.json --profile marketing --style native -o out/wrapped.html
```

Команда `python3 scripts/build.py --demo --profile marketing --style native -o out/demo.html` соберёт выдуманный пример. Для эпизодов года передай файл истории вторым аргументом. [Формат Memory Mode](references/story.md)

| Параметр | Что меняет |
| --- | --- |
| `--profile dev\|marketing\|founder` | Приоритет экранов и архетипы |
| `--style classic\|terminal\|native` | Палитру деки. По умолчанию `classic` |
| `--tone warm\|dry\|roast` | Системные подписи. По умолчанию `warm` |
| `--lang en` | Английские подписи |
| `--accent '#8B6EE8'`, `--no-brand` | Цвет акцента, видимость подписи на финале |
| `--names` | Показ названий, если они уже есть во входном JSON |

Раньше заданные `--style aim\|blue\|paper` и `--theme dark\|paper` продолжают работать как палитры.

## Открыть деку и сохранить картинки

Листай стрелками, пробелом или свайпом. На компьютере рядом с экраном видны меню и ветка. На узком экране ветка открывается снизу. Меню открывает следующий экран после просмотра предыдущего и хранит прогресс для каждой деки отдельно.

Кнопка «сохранить» открывает PNG 9:16 и 1:1, копирование и экспорт выбранных открытых экранов в ZIP, борд или коллаж до четырёх карточек. PNG содержит псевдонимы, личные цитаты, решения и эпизоды остаются в HTML. Итоговый PNG включает имя или ник с обложки.

Видео для сторис и рилс собирает `uv run --with playwright python scripts/reel.py out/wrapped.html`: 9:16 из всех экранов со сменой через растворение, `--screens 1,6,9,15` выбирает экраны, `--format square` даёт 1:1. Нужен ffmpeg. Картинки и кадры видео несут подпись «AI Mindset Wrapped · wrapped.lab.aimindset.org», `--no-brand` её убирает.

`?s=N` выбирает доступный экран. `?sound=0` запускает деку тихо. `?still` отключает движение и звук. Для просмотра любого экрана без изменения прогресса открой `?s=N&still`. Режимы `?s=N&png` и `?s=N&png=1x1` показывают версию PNG без панели управления.

Коллектор сохраняет названия только с `--names`, а текст первого наблюдаемого запроса – только с `--first-prompt`. Крючок года выбирает человек. Эту цитату передают с отдельным согласием. [Поля для маркетолога и основателя](SKILL.md#добавить-подтверждённые-данные)

## Командный срез

Команда собирает общий экран из личных файлов: каждый запускает skill у себя и отдаёт только цифры. `python3 scripts/team.py a.json b.json --team "Команда" --html out/team.html` собирает страницу среза, `scripts/build.py … --team out/team.json` добавляет экран команды в личную деку. Понимает и `wrapped.json` этого skill, и файлы стены команды AI Mindset. [Пример: команда AI Mindset, хакатон 11.12.2026](examples/team/team.json)

Механики подсмотрены в трёх проектах. [Claude Wrapped](https://github.com/nateherkai/claude-wrapped), [AI Wrapped](https://github.com/alexey-muzyka-1/ai-wrapped), [AI Wrapped в Trabun Skills](https://github.com/danieltrbn/trabun-skills/tree/main/skills/ai-wrapped)

[Лицензия MIT](LICENSE) · [Сторонние материалы](THIRD_PARTY.md)
