# Market Research OS

Плагин для Claude Code: исследование рынка и product discovery от вопроса до решения «заходить, менять курс или остановиться». Агенты ищут факты в открытых источниках, калькуляторы считают, вы проводите интервью и принимаете решения. Факт записывается только с дословной цитатой из сохранённой страницы, и число должно стоять в этой цитате.

Начать: `/market-research-os:research-new <направление>`. Вести дальше: `/market-research-os:research-auto <папка>`.

## Что нужно

Claude Code, Python 3 и [uv](https://docs.astral.sh/uv/). Без `uv` подойдёт Python 3.11 или новее с библиотеками pyyaml, jsonschema и markdown-it-py.

## Что плагин запускает, отправляет и хранит

- `scripts/mros` запускает движок на Python через `uv run --frozen`. При первом запуске `uv` скачивает три библиотеки с PyPI по `uv.lock` в `~/.cache/mros`.
- Агенты ищут и открывают страницы через WebSearch и WebFetch. `mros source add --fetch` скачивает публичную страницу напрямую, чтобы сохранить её точный текст. Локальные и внутренние адреса запрещены.
- Исследования и база знаний хранятся в папках `research/` и `knowledge/` вашего проекта. Плагин никуда их не отправляет, телеметрии нет.
- `mros serve` поднимает страницу отчёта на `127.0.0.1`. Страница загружает шрифт Onest с Google Fonts.
- Хук `Stop` один раз просит закончить этап, если его проверка красная. Отключить: `MROS_ALLOW_STOP=1`. Хук после WebFetch предупреждает о скрытых командах для ИИ на странице.

## English

Evidence-first market research for Claude Code, from the question to a go, pivot or stop decision. Reports are in Russian. See the [repository](https://github.com/tropheemouve/market-research-os) for details. Licence: PolyForm Noncommercial 1.0.0.
