Служебные скрипты разработчика движка; исследователю они не нужны. Плагин пользователя запускается через `plugins/market-research-os/scripts/mros`, а это другая папка.

- `build_demo.py` — собирает синтетическое исследование в `examples/demo-synthetic/` (`make demo`).
- `build_gallery.py` — собирает галерею графиков `examples/lieflat-gallery.html`.
- `measure_context.py` — меряет статичный контекст агентов и оркестратора; итоги записаны в `docs/token-budget.md`.
- `validate-skills.sh` — проверяет навыки в `plugins/market-research-os/skills/`: заголовок, лимит строк, ссылки на справочники.
