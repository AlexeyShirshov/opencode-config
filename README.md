# opencode — кастомные настройки машины (WSL Ubuntu-22.04)

Снимок пользовательской конфигурации opencode. Секреты в репозиторий не попадают.

## Структура и соответствие путям на машине

| В репозитории | Куда восстанавливать |
| --- | --- |
| `config/` | `~/.config/opencode/` |
| `dot-agents/skills/`, `dot-agents/.skill-lock.json` | `~/.agents/` (`skills/` — глобальный compatibility-источник: виден **всем** профилям без `skills.paths`) |
| `data/memory.json` | `~/.local/share/opencode/memory.json` |
| `home/.bash_aliases` | `~/.bash_aliases`; `~/.bashrc` — настройка машины и в репозиторий не входит |
| `home/.local/bin/clean-stale-dotnet-binobj.py`, `home/.config/systemd/user/clean-stale-dotnet-binobj.{service,timer}` | `~/.local/bin/clean-stale-dotnet-binobj.py`, `~/.config/systemd/user/clean-stale-dotnet-binobj.{service,timer}`; ежедневная (04:00, `Persistent=true`) чистка `bin`/`obj` .NET-проектов под `~/sources`, которых не касались >3 дней; установка — §Восстановление |
| `herdr/` | `~/.config/herdr/` и локальный плагин `workspace-size` (выкат — `herdr/install.sh`) |

`config/` содержит:

- `opencode.jsonc` — `permissions` (V2-массив правил), `plugins` (superpowers — набор курируется до одного `brainstorming`, виден **только `architect`**: глобальный `skill: brainstorming → deny` действует лишь на агентов без своего allow, поэтому агент с бланкетным `skill: "*": allow` (сейчас — `pdca-orchestrator`) дополнительно глушит его у себя per-agent; см. `superpowers-skills-keep.txt` и `AGENTS.md`). Для навигации по C# MCP-сервер `codegraph` (`@sdsrs/code-graph`; граф по именам, не семантический анализ) объявлен в профилях (`profiles/*.jsonc`). Настройки LSP для V1 хранятся в `v1/`.
- `AGENTS.md` — глобальные правила для всех сессий: git (коммит/пуш только по явной просьбе), C#-навигация через `codegraph` (граф по именам, семантику сверять сборкой), скиллы (superpowers; при «по циклу» позвоночник — `pdca-dotnet`, bootstrap superpowers его не подменяет; русские триггеры) и маршрутизация по тирам («Tier routing»: решения → `architect`, факты → `scout`, код → `coder`).
- `tools/` — вспомогательные скрипты (`sync-roles.mjs`, `curate-skills.mjs`, `pdca-fleet.sh`). `tools/roslyn-cli/` — устаревшая локальная копия CLI roslynq, больше не используется.
- [`plugins/soft-factory/`](config/plugins/soft-factory/README.md) — серверный плагин. Команда `/soft-factory` запускает роли PDCA и сообщает об их результатах в чате.
- `cli.json` — клиентские настройки V2: theme/keybinds/attention (встроенный звук/уведомления выключены: в WSL нет рабочих PCM-устройств) и список CLI-плагинов — `plugins/git-status/` (**пакет-каталог**: `package.json` → `exports["./tui"] → tui.tsx`), `replace: "sidebar.footer"` и одна строка `~/path:branch ~13 ?2 …` как в V1 (встроенный `opencode.sidebar.footer` подавляется: теряются его клик-перенос сессии по пути и подсказка `Getting started`), и `plugins/sidebar-plugins/` (`append: "sidebar.content"` — секция `Plugins` под секцией `MCP`: по умолчанию **только то, что уходит в промпт** — серверные плагины с контекстными хуками (`tool`/`prompt`/`config`/`agent`/`skill`/`reference`/`mcp`) и builtin-плагины из таблицы, снятой с кода builtin-плагинов в бинаре opencode v2.0.28 (не по префиксу id): Tools/Prompt/Agent/Skill/Config/MCP — 28 из 88 в этом профиле, остальные 60 (провайдеры, бэкенды websearch, VCS, интеграции, инфраструктурные `config.*`) в промпт не пишут; `prompt.openai/anthropic/kimi/meta/arcee` привязаны к провайдеру и для чужой модели скрыты (`openai-only` и т.п.), незнакомые id помечаются `unclassified`; у локальных серверных плагинов каналы определяются сканом их исходников, для `package` исходники недоступны — считаются влияющими; CLI/TUI-only плагины (`git-status`, сам `sidebar-plugins`) в промпт не попадают и по умолчанию скрыты; опции `scope` = `context` (по умолчанию) \| `user` (все свои, включая CLI/TUI-only) \| `all` (плюс builtin и всё не влияющее), `interval` — мс, по умолчанию 15000, `enabled`). `tui.json` — legacy V1, для плагинов не читается. Обнаружение CLI-плагинов в V2 берёт только `.ts`/`.js` и каталоги-пакеты — одиночный `.tsx` не подхватывается. `plugins/clear-session/` — `/clear` из V1, портированный на V2 CLI-API (`keymap.layer` → слэш-команда и палитра): архивирует текущую сессию (`client.session.update({ archived: true })`, в V2 архивация живёт **только** в HTTP API — команды `session.archive` нет), закрывает её вкладку и уводит на пустую сессию (home-экран = будущая сессия, запись создаётся с первым промптом); опция `newSession: false` — только архив, без ухода; встроенную `session.clear` V2 (тот же `/clear`, но без архивации — только уход на home) плагин переопределяет: тот же id + `priority: 1000` у слоя, иначе в автодополнении два `/clear`; там же вторая команда `/archive` — отдельным id, потому что `slash.aliases` V2 раскрывает вместе с канонической строкой, и `/archive` показывал бы команду дважды
- `themes/` — пользовательские темы CLI V2 (`$schema: https://opencode.ai/theme.json`), имя темы = имя файла без `.json`; `themes/one-dark-pro.json` — One Dark Pro из VS Code (фон `#282c34`, панели/сайдбар `#21252b`, подсветка строки `#2c313c`, границы `#181a1f`, комментарии `#7f848e`, синтаксис One Dark: `#c678dd`/`#61afef`/`#e06c75`/`#98c379`/`#d19a66`/`#e5c07b`/`#56b6c2`). В файле — полное дерево `base` и только тёмный режим (`dark.hue`); в светлом режиме opencode берёт его же (тема без `light`), поэтому в `cli.json` зафиксирован `"mode": "dark"`. Читаются только `.json`: `<config>/themes/` глобально и `.opencode/themes/` в проекте, ближняя к текущему каталогу тема вытесняет одноимённую; выбор темы и режим — в `cli.json` (`theme.name`/`theme.mode`), не в `opencode.json`. Проверка — загрузкой в песочнице: `OPENCODE_CONFIG_DIR=<dir с themes/ и cli.json> opencode --standalone` (в TUI должны появиться `#282c34`/`#7f848e`).
- `plugins/` — серверные V2-плагины (default-export `{ id, setup }`, автообнаружение из `plugins/`): `wsl-notify` — из npm-пакета, локального файла в `plugins/` больше нет (Windows Toast через WinRT + звук `<audio>` на `permission.asked`/`form.created`/`session.execution.succeeded` (complete; легаси `session.idle` склеивается с ним по `done:<sessionID>`, переarm — на `session.execution.started`)/`session.execution.failed` (error, текст из `data.error.message`) — в V2 вопросы приходят как форм-события, V1-события `question.asked` больше нет; non-activating, `powershell.exe -WindowStyle Hidden` через `node:child_process`; путь к powershell не зашит — опция `powershell`/`WSL_NOTIFY_POWERSHELL` → PATH (`powershell.exe`, `pwsh.exe`) → Windows-маунты из `/proc/mounts` (`drvfs`/9p: `<mount>/Windows/System32/WindowsPowerShell/v1.0/powershell.exe`, `<mount>/Program Files/PowerShell/7/pwsh.exe`), битый override откатывается к автопоиску с предупреждением; тот же файл несёт V1-совместимость: default-export `{ id, setup, server }`, V1 зовёт `server()` (объектная форма — с 1.18.29), зависимостей нет; дедуп по id запроса — состояние на `globalThis` через `Symbol.for`, потому что V2 поднимает один и тот же плагин по разу на активацию локации: в одном процессе живут несколько инстансов со своими графами модулей, все на одном потоке событий, и без общего состояния каждый даёт свой тост на событие (замер: 5 инстансов → 5 тостов на одну форму, после дедупа — 1 тост + 4 skip); grace-окно для пермишенов (`graceMs` = 500 мс, env `WSL_NOTIFY_GRACE_MS` (для локально обнаруженного файла, где options недоступны): тост откладывается, `permission.replied` внутри окна его отменяет — спасает при `session.permissions: "autoaccept"`, где TUI отвечает мгновенно, а `permission.asked` всё равно приходит); субагентские завершения отсекаются по `parentID` из события `session.created` (опция `subagentComplete`); обработчик никогда не **дожидается** обращения к серверу: `ctx.session.get`, который ждут внутри обработчика, для сессии, завершающейся в этот момент, не возвращается вообще (проверено живьём: обработчик встаёт на вызове, страховочный таймаут не срабатывает, инстанс висит до рестарта сервиса), поэтому для сессий, созданных до загрузки плагина (имя и `parentID` в потоке не приходят), то же чтение делается **отцепленным** (`fire-and-forget`, без await, на первом же событии сессии — к завершению хода ответ успевает прийти), и если оно не вернётся, тост всё равно уходит с заголовком `opencode`; короткие ходы (`minTurnMs` = 500 мс, env `WSL_NOTIFY_MIN_TURN_MS`): ход короче порога не тостит, метка ставится на `session.execution.started`, без метки (плагин поднялся посреди хода) тост всё равно есть — fail-open; опции `powershell`/`graceMs`/`minTurnMs`/`subagentComplete`/`sound.*`/`maxTitle`/`maxMessage`; `npm test` — 36 проверок на подставном powershell (тост/тишина в окне/склейка/субагент/ошибка/короткий ход/формы 1.18.x); диагностика — `WSL_NOTIFY_DEBUG=1` пишет решения в `$TMPDIR/opencode-wsl-notify.log` (`WSL_NOTIFY_DEBUG_LOG` меняет путь); канонический источник — `AlexeyShirshov/skills:opencode/plugins/wsl-notify`, публикуется как npm-пакет `wsl-notify` (обновления — `opencode plugin check` / `opencode plugin update wsl-notify`); на 1.18.x плагин работает **только файлом** (`~/.config/opencode/plugins/wsl-notify.js`) — npm-путь там пакет ставит, но событий не получает (проверено на 1.18.35: у пакетов зовётся лишь `setup(ctx)` без потока событий), а V1-события (`session.idle`/`session.error`/`question.asked`) и имя сессии из `properties.info` поддержаны с 1.0.1), плюс CLI-плагины `git-status/` и `sidebar-plugins/` (id `sandbox.sidebar-plugins`; `data.ts` — чистая логика: `client.plugin.list({ location })` → строки, builtin классифицируются по таблице вердиктов, снятой с кода builtin-плагинов в бинаре v2.0.28 (Tools/Prompt/Agent/Skill/Config/MCP = влияют; провайдеры/websearch-бэкенды/VCS/интеграции/инфраструктурные `config.*` = нет; `prompt.*` — с привязкой к провайдеру; неизвестные id → `unclassified`), у локальных серверных плагинов контекстные каналы определяются сканом исходников (`tool.transform`, `session.hook("prompt")`, …) — так `roslyn` помечается как `tool`, а `wsl-notify` (только `event.subscribe`) в контекстную секцию не попадает; CLI-only каталоги из `<config>/plugins` и `<location>/.opencode/plugins`, которых нет в серверном списке (`git-status` и сам `sidebar-plugins`), видны только при `scope: "user"`/`"all"`, потому что в промпт они не пишут; `tui.tsx` — секция, счётчики, сворачивание (состояние в `storage.store` → `~/.local/state/opencode/latest/tui/plugin.sandbox.sidebar-plugins.view.json`); API менеджера TUI-плагинов внешним плагинам недоступно, поэтому TUI-only записи идут только через каталоги) и `clear-session/` (`keymap.layer` → `/clear` и палитра, без собственного keybind). V1-версии плагинов (включая снятые `terminal-title.js`, `response-timestamp.js`, `sidebar-todo.tsx`) сохранены в `v1/plugins/` — что и почему см. `v1/README.md`.
- **Условный контекст** (то, что секция `Plugins` не показывает как «в промпте», но может туда попасть): `prompt.<provider>` — только со своим провайдером (для deepseek/zen не влияют); `opencode.vcs.git` — в таблице как `env`, потому что core-инструкция `<env>` печатает `Is directory a git repo: yes|no` из `vcs.type`; `opencode.warming` — выключен, пока в конфиге нет ключа `warming`, при включении генерирует keep-alive ходы в сессии (сообщения остаются в контексте); `provider.*`/`models.dev` — контента не добавляют, но задают лимиты модели, то есть бюджет контекста и порог компакции; `command`/`config.command` — списка команд в промпте нет, но текст запущенной команды становится сообщением; `config.image` (пере-кодирование картинок → их вес в токенах) и `config.formatter` (его вывод может попасть в tool-result); `tool.input.repair` правит уже лежащие в транскрипте аргументы тул-колов; вне таблицы — `provider.*.options.body`/`headers` из конфига, которые могут подмешать в запрос произвольные поля (в т.ч. системный текст).
- `/btw` — встроенная боковая команда V2 TUI; архив пользовательской V1-реализации — в `config/v1/`.
- `agents/` — общие markdown-роли (промпт + права/шаги в frontmatter; **модели тут не хардкодятся** — только ярлык `# tier: cheap|medium|strong`, см. §Тиры ролей): роли PDCA-цикла — `pdca-executor` («руки», cheap), `pdca-planner` (PLAN Decide, medium), `pdca-check` (CHECK Triage, medium), `pdca-security-auditor` (безопасность, medium), `pdca-escalate` (strong) — плюс `scout`/`pdca-scout` (GATHER: факты из исходников/доков/вики/инета, строго read-only, cheap). `architect` — **primary**-агент medium-тира для решений (требования/дизайн/спеки/планы; из superpowers ему доступен единственный скилл `brainstorming` — он разрешён только архитектору глобальным `permission.skill` + его собственным `allow`); ему правами запрещены `read`/`grep`/`glob`/`bash`/`edit`/`webfetch`/`websearch` и все MCP (default-deny `"*"`), поэтому любой серфинг уходит в `scout` (см. `AGENTS.md` → «Tier routing»). Плюс `pdca-orchestrator` (cheap) — общий диспетчер семейства: входная ступень свежего диспетча (`form=UNDECIDED`, один вызов `pdca-planner`, затем принятие решения) и три контекста исполнения: `cycle-control` (один уже спланированный цикл), `campaign-control` (incremental-кампания: durable-состояние, счётчики, знание, бюджет, восстановление по checkpoint) и `collection-lane` (группа коллекции в своём worktree, вход `COLLECTION TASK PLAN`, handoff `plan_handoff`); задачу он **не классифицирует** — форму, контракт и оверлей выбирает единственный PLAN `pdca-planner`, оркестратор грузит названный контракт и роутит решения ролей; при недоступности — flat primary fallback. `architect` в цикле не участвует: он решает сам (интервью/дизайн/спеки/планы), делегируя только факты `scout` и записи `coder`. **PDCA-цикл оркеструет только cheap-tier primary** (по эффективному тиру профиля, не по имени агента); решения PLAN/replan, вердикт CHECK и эскалацию оркестратор делегирует `pdca-planner`/`pdca-check`/`pdca-escalate`, решение `pdca-escalate` только роутит (`pdca-planner`/`pdca-executor`/STOP), права дорогих ролей не расширяются.
- `profiles/` — `deepseek.jsonc`, `gp.jsonc` (дефолтная модель, **привязка ролей** в блоке `agent` — см. §Тиры ролей, MCP-серверы, skills paths; открываются алиасами `oc-ds`/`oc-gp` через `OPENCODE_CONFIG`). В `provider.*.options` заданы `headerTimeout: 60000` и `chunkTimeout: 180000` (дефолт opencode — 300000): мёртвый сокет при смене Wi-Fi/сети всё равно ловится по `chunkTimeout` быстрее дефолтных 5 минут, но 30с на чанк давали ложные ошибки `SSE read timed out` (стрим-ошибка `ResponseStreamError`) и `ProviderHeaderTimeoutError` на длинном reasoning — 180с/60с оставлены с запасом; ошибка помечена retryable, и opencode переподключается (бэкофф с 2 с). У zen-провайдера (strong-роли) запас по чанку больше — 300с. Плюс `experimental.subagent_depth: 3` (дефолт `1`; **V2** читает глубину только из `experimental` — top-level `subagent_depth` он отбрасывает с WARN `omitted unsupported legacy setting`, и глубина падает до 1): без него субагент `pdca-orchestrator` не может сам запускать субагентов, и `pdca-collection` падает в плоский primary-fallback.
  - **`deepseek.jsonc` (алиас `oc-ds`) — основной рабочий профиль**, включает всё: (1) обычная работа — дефолт-агент `build` с полными инструментами на cheap-тире; (2) **PDCA-цикл — по единственному входу `pdca`** (`config/skills/pdca/SKILL.md` — подробный контракт и базовый цикл; `pdca-coder`/`pdca-dotnet` — оверлеи для кода и .NET, `pdca-collection`/`pdca-incremental` — формы, которые грузит PLAN): пользователь просит «по циклу»/«через PDCA» → агент грузит `pdca`, единственный PLAN выбирает форму (обычный цикл / incremental / collection) и оверлей (`coder` / `coder+.NET`) и ведёт `PLAN → DO → CHECK → ACT` с гейтами, статус-файлом цикла как источником истины (план пишется до подтверждения плана пользователем, журнал прогресса — на каждом событии; todo-фазы `P:`/`D:`/`C:`/`A:` — обязательное зеркало, ровно одна активная фаза, параллельные единицы `D` — в статус-файле), параллельными потоками DO (код∥тесты∥доки) и CHECK (аудит∥тест∥док∥перф∥security*), loop-back по счётчикам: цикл `<N>` (растёт только в ACT) + ревизия плана `r` + попытка `n/3` в пределах ревизии (`CHECK → DO` инкрементирует `n`, реальный пересмотр плана сбрасывает `n` в 1, третий провал CHECK той же ревизии → эскалация до 4-й попытки), режимом единиц (последовательно / параллельно в дереве / ворктри — решает `pdca-planner`), автономным режимом (без вопросов), handoff в ACT, самопроверкой (красные флаги/режимы отказа), восстановлением после компакта, доказательством вместо отчёта (verification-before-completion, систематическая отладка) и защитой от инъекций. Тиры ролей заданы блоком `agent` этого же профиля (cheap — `coder`/`scout`/`pdca-executor`/`pdca-orchestrator` (с `dotnet-*`-линзами), medium — `pdca-planner`/`pdca-check`/`pdca-security-auditor`/`architect`, strong — `pdca-escalate`; конкретные id моделей — только в этом блоке) — §Тиры ролей. Это привязка **профиля**: сам скилл `pdca` моделей не содержит — только роли, таблица «Требования к хосту» и `assets/opencode-agents/*.md` с ярлыками `# tier:` (без `model:`; публикуемо на skills.sh; конкретную модель пользователь ставит в конфиге агента). Роли распределены так: `architect` и `pdca-check` (medium CHECK) — провайдер `openai` (ChatGPT Plus, token sharing) напрямую; `pdca-planner` — Argon из подписки Go; `pdca-escalate` (strong, Sonnet) — провайдер `opencode` (Zen Console, OAuth) напрямую, без локального прокси. Прокси `zen-cache-proxy.mjs` удалён: после OAuth-логина Console запросы через него уходили без авторизации, и upstream отвечал 401 `Missing API key` (молча падал `pdca-escalate`). Отдельного primary-`plan` нет: и старт, и возврат CHECK → PLAN / DO → PLAN делает субагент `pdca-planner`. Оркестрация цикла — **cheap-only** (эффективный тир профиля, не имя агента); medium/strong primary цикл не диспетчеризует, а вне цикла решения остаются за `architect`. Все агенты цикла (`pdca-scout`/`pdca-planner`/`pdca-check`/`pdca-executor`/`pdca-security-auditor`/`pdca-escalate`/`pdca-orchestrator`) определены целиком в общих `agents/*.md`; в профиле для них — только привязка моделей (блок `agent`, §Тиры ролей). Проектные инварианты/регистры/toolchain подключаются локальным конфигом проекта (в nextorm — `.opencode/nextorm-pdca.md` через проектный скилл `.opencode/skills/nextorm-pdca/SKILL.md`), правки кода и регистров делает `coder`.
  - `oc-ds` использует общий фоновый сервер, а `oc-gp` — приватный сервер (`--standalone`). [Закрепите профиль `ds` за общим сервером](#закрепите-профиль-ds-за-общим-сервером), чтобы после рестарта он не зависел от окружения запустившего его клиента. Обёртки не передают `-c`: без `--session` они открывают новый сеанс. Отдельного instructions-файла у профилей нет: OpenCode сам передаёт агенту список скиллов, поэтому `pdca` срабатывает по описанию, а оверлеи `pdca-coder`/`pdca-dotnet` грузятся при явном вызове.
- `skills-deepseek/` — полный пак скиллов (173 шт., исходно dotnet-набор): **не сканируется**, описания не стоят контекста; регаются только симлинки из `skills-deepseek-curated`. Сюда же по умолчанию ставим новые/сторонние скиллы (правило — `config/AGENTS.md` §Install slot), читаются по требованию как `~/.config/opencode/skills-deepseek/<name>/SKILL.md`. Writing/editing-скиллы (`humanizer`, `humanizer-ru`, `writing-guru`) в паке не живут — они в `skills-gp/`; `skill-creator`, `writing-for-agents` и `bro` — в глобальном `dot-agents/skills/`.
- `skills/` — общая папка скиллов opencode (`~/.config/opencode/skills/`): **вендоренная копия** из skills repo (правится только там, см. §Матрица синхронизации); глобальный discovery, видна **всем** профилям без `skills.paths`. Здесь лежит вся семья PDCA (в `oc-gp` она закрыта правом `skill: pdca* → deny` — файлы общие, потому что вендоренные тесты жёстко привязаны к `config/skills/pdca`): `pdca` — единый вход и базовый цикл (подробный контракт, общий для `oc-ds`/`oc-gp`/sandbox), `pdca-coder`/`pdca-dotnet` — оверлеи (код; .NET наследует coder), `pdca-collection`/`pdca-incremental` — формы, которые грузит PLAN. Все пять model-agnostic (роли + `assets/opencode-agents/*.md` без `model`; интерфейс на английском — публикуемо на skills.sh) и с диаграммами в `assets/diagram/` (роли/ступени, без вендоров). Формы: обычный цикл — последовательные зависимые шаги; incremental — метод/объём ещё неизвестны, шаги идут по добытому знанию; collection — независимые задачи: список → собственный PLAN каждой задачи (ALL-barrier) → параллельные группы (worktree на группу) → продолжение сохранённого PLAN с DO, задачи внутри группы последовательно (ветка + автокоммит), merge группы `git merge --no-ff`. Агент-обёртка — `agents/pdca-orchestrator.md` (cheap-тир: входная ступень для свежего неклассифицированного диспетча — ровно один вызов `pdca-planner`, — и три контекста исполнения `cycle-control`/`campaign-control`/`collection-lane`), задачу он не классифицирует — форму и оверлей выбирает PLAN. Несколько **независимых** циклов (по фиче на ворктри; сессия — своя в ручном режиме, подряд в одной в автономном) — это **не скилл**, а запуск скриптом `tools/pdca-fleet.sh` (создаёт ворктри и стартует N сессий; merge — вручную, см. `--help`). Проекты могут дополнять `pdca-coder`/`pdca-dotnet` своим оверлеем: файл в `instructions` проекта или проектный скилл в `.opencode/skills/` (грузятся на старте сессии / по вызову `skill` соответственно).
- `skills-gp/` — скиллы только профиля `oc-gp`: `habr-article` и `slidev`, `copy-editing`, `humanizer`, `humanizer-ru`, `writing-guru`. Глобальная папка `skills/` для gp не закрывается; PDCA в gp запрещён правилами профиля (`skill: pdca* → deny`, `subagent: pdca-* → deny`). Запускать gp только через `oc-gp` (он поднимает приватный сервер, `--standalone`): общий сервер отдаёт конфиг профиля, с которым стартовал первым, и тогда эти скиллы и запреты не применяются.
- `dot-agents/skills/` (`~/.agents/skills/`) — **глобальный** набор для обоих профилей (compatibility-источник opencode, без `skills.paths`): `find-skills`, `skill-creator`, `writing-for-agents`, `bro`. Сюда же — любой скилл, который нужен и `oc-ds`, и `oc-gp`.

## Тиры ролей: где привязаны модели

Агенты в `config/agents/*.md` — это **роли** (prompt, permission, mode, steps), без `model:`.
В frontmatter остаётся только ярлык `# tier: cheap|medium|strong`. Конкретную модель к роли
привязывает **хост** (профиль), а **проект** может переопределить:

| Тир | Роли |
| --- | --- |
| cheap | `scout`, `pdca-scout`, `coder`, `pdca-executor`, `pdca-orchestrator` |
| medium | `architect`, `pdca-planner`, `pdca-check`, `pdca-security-auditor` |
| strong | `pdca-escalate` |

Конкретные id моделей живут **только** в конфиге хоста — блок `agent` (поле `model` у роли) и
ключи `model`/`small_model` в `config/profiles/*.jsonc`. В ролях, скиллах, доках и
комментариях модель не называется — только тир.

`oc-gp` не содержит привязок PDCA-ролей и запрещает их правами профиля (`skill: pdca* → deny`,
`subagent: pdca-* → deny`); не-PDCA роли (`architect`, `coder`, `scout`) привязаны так же, как в `oc-ds`, а `model` профиля (дефолтный агент) может стоять
на другой. Без привязки субагент **наследует модель оркестратора**, а primary `architect`
падает на `model` профиля — поэтому привязка обязательна там, где нужен не-дефолт.

Роль `pdca-orchestrator` приходит из семьи `pdca` (копия раннера есть в каждом её скилле) и работает в трёх контекстах — `cycle-control` (один уже спланированный цикл), `campaign-control` (incremental-кампания) и `collection-lane` (группа коллекции в своём worktree);
`model:` не задаёт — поэтому привязана здесь явно: без привязки оркестратор унаследовал бы модель
дорогого primary. Сам агент — `config/agents/pdca-orchestrator.md`, общий ассет — `config/skills/pdca/assets/opencode-agents/pdca-orchestrator.md`.

**Переопределение в проекте** — своя `.opencode/opencode.jsonc`; достаточно указать только
изменённые роли (проектный конфиг мержится после профиля):

```jsonc
{ "agent": { "pdca-escalate": { "model": "<provider>/<model-id>" } } }
```

Механика (проверено по исходникам opencode): markdown-агент и JSON `agent.<имя>` мержатся,
JSON побеждает (`packages/opencode/src/agent/agent.ts`, `if (value.model) item.model = …`);
порядок уровней — глобальный конфиг → `OPENCODE_CONFIG` (профиль) → проектные
`opencode.json(c)` → директории (`~/.config/opencode`, затем проектные `.opencode`,
`packages/opencode/src/config/paths.ts`). Отсюда правило: **`model:` в markdown не возвращать** —
он перебьёт привязку из профиля (глобальная директория агентов мержится позже профиля).

## Матрица синхронизации

Направление правок — всегда одно: **skills repo → этот снимок → хост**
(полный порядок — `AGENTS.md`, §1–3). Скиллы и плагины правятся только в skills repo и
попадают в `config/skills`/`config/plugins` исключительно через
`bun config/tools/vendor-skills.mjs --fix` (он же `--check` — гейт против правки копии на
месте). Всё остальное (`AGENTS.md`, агенты, профили, `cli.json`, `tools/`, `home/`) правится
здесь. Рабочая копия на машине обновляется **только явным выкатом** по просьбе — ничего не
раскатывается автоматически. Что менять/проверять:

| Что меняешь | Что обновить и проверить |
| --- | --- |
| `config/skills/<name>/**` | **Вендоренная копия** из skills repo (`skills/<name>/`; сейчас там только семья `pdca`): правится только там, в снимок — `bun config/tools/vendor-skills.mjs --fix` (пишет пин коммита и хеши в `skills.lock.json`). Ручная правка здесь ловится `--check` (exit 1). Выкат на машину — `~/.config/opencode/skills/<name>/**` (`cp -a` + `diff -rq`), только явно. Детали по `assets/**` — в следующих строках |
| `config/skills-gp/<name>/**` | Скиллы только профиля `oc-gp` (`habr-article`, `slidev`, `copy-editing` — из skills.sh; `humanizer`, `humanizer-ru`, `writing-guru` — из пака): источник здесь, installed `~/.config/opencode/skills-gp/<name>/**` (`cp -a`), только явным выкатом. В `config/skills/`, `config/skills-deepseek/` и `dot-agents/skills/` их быть не должно |
| `dot-agents/skills/<name>/**` | **Глобальные** скиллы для всех профилей (`~/.agents/skills/` — compatibility-источник opencode): `find-skills`, `skill-creator`, `writing-for-agents`, `bro`. Источник здесь, installed `~/.agents/skills/<name>/**` (`cp -a`). В профильные наборы (`config/skills-gp/`, `config/skills-deepseek/`) не дублируются |
| `config/skills/<name>/assets/**` | **Источник — `../skills/skills/<name>/assets/**`**, после правки там — `vendor-skills.mjs --fix`; installed `~/.config/opencode/skills/<name>/assets/**` (каталог скилла копируется целиком); для `pdca-dotnet` — `assets/opencode-agents/*.md` (промпты ролей без `model:`) и `assets/diagram/`: `gen_pdca.py` + `pdca-hand.{svg,html}` (светлая) и `pdca-hand-dark.{svg,html}` (тёмная) — ручная раскладка (оркестратор + фазовые блоки + граф состояний) на двух палитрах, пересобирать `python3 gen_pdca.py` (пишет файлы рядом с собой); archify-выгрузка (`workflow.json` + `pdca-dotnet.html`) удалена и не поддерживается; для `pdca-coder` — `config/skills/pdca-coder/assets/diagram/`: только ручная раскладка `gen_pdca.py` → `pdca-coder-hand.{svg,html}` (светлая) и `pdca-coder-hand-dark.{svg,html}` (тёмная), пересобирать `python3 gen_pdca.py` (archify-viewer не используется) |
| `config/skills/pdca-coder/**` | **Источник — `../skills/skills/pdca-coder/**`**, в снимок только `vendor-skills.mjs --fix`; installed `~/.config/opencode/skills/pdca-coder/**` — стек-агностичный PDCA-контракт для кодовых задач (весь каталог копируется целиком: `cp -a config/skills/pdca-coder ~/.config/opencode/skills/pdca-coder`) |
| `config/skills/pdca/**` + `config/agents/pdca-*.md` | скилл — **источник `../skills/skills/pdca/**`**, в снимок только `vendor-skills.mjs --fix`; агенты — источник здесь. installed `~/.config/opencode/skills/pdca/**` (`cp -a config/skills/pdca ~/.config/opencode/skills/pdca`) — **единый вход** семьи и доменно-нейтральный базовый цикл: один PLAN выбирает форму (обычный цикл / incremental / collection) и оверлей (`pdca-coder`, `pdca-dotnet`), `pdca-collection`/`pdca-incremental` он грузит сам, а оверлеи пользователь называет явно. Роли — агенты `config/agents/pdca-{planner,executor,check,escalate,scout,security-auditor}.md` + общий диспетчер `pdca-orchestrator` (ставятся как остальные `config/agents/*.md`): `pdca-planner`/`pdca-check`/`pdca-security-auditor` — medium, `pdca-escalate` — strong, `pdca-executor`/`pdca-scout` — cheap; id моделей — только в блоке `agent` профиля (§Тиры ролей). Role-assets: `config/skills/pdca/assets/opencode-agents/*.md` — канон шести общих ролей (`pdca-planner`, `pdca-check`, `pdca-executor`, `pdca-scout`, `pdca-escalate`, `pdca-orchestrator`), у `pdca-coder`/`pdca-dotnet` те же шесть — байт-в-байт зеркала плюс специалист `pdca-security-auditor` |
| `config/agents/*.md` | installed `~/.config/opencode/agents/*.md`; список агентов и тиры в README; привязка моделей — блок `agent` в `config/profiles/*.jsonc` (§Тиры ролей), в markdown `model:` не возвращать. Настройки и тела PDCA-ролей — **зеркало** вендоренных role-assets: канон шести общих ролей живёт в skills repo (`skills/pdca/assets/opencode-agents/*.md`, у `pdca-coder`/`pdca-dotnet` — байт-в-байт копии), специалист `pdca-security-auditor` — в `pdca-dotnet`; сюда они приходят только через `vendor-skills.mjs --fix`, а `config/agents/pdca-*.md` сверяет `sync-roles.mjs` (см. строку про него). Хост-специфичные правки ролей — в профиле (`agent`-блок), не в зеркалируемом файле. Бланкетный `skill: "*": allow` перекрывает глобальный `brainstorming: deny`, поэтому `config/agents/pdca-orchestrator.md` дублирует `brainstorming: deny` у себя (и так же — ассеты `config/skills/pdca*/assets/opencode-agents/pdca-orchestrator.md`: host-версия и все пять ассетов должны совпадать). Дефолт-денaj у primary (`"*": deny` + allow-лист) режет и **контекст** (скрывает MCP и лишние тулзы); у дорогих ролей `skill`/`subagent` сужены allow-листом, поэтому неиспользуемые скиллы и субагенты не грузятся (замер: `architect` ≈4.9k, `pdca-security-auditor` ≈6.8k, `pdca-planner` ≈3.7k). Внимание: `opencode run --agent <subagent>` падает в `build` — измерять контекст субагентов только реальным запуском субагента |
| `config/plugins/**`, `config/v1/**` | `config/plugins/<vendored>` (`git-status`, `zen-failover`, `clear-session`, `soft-factory`) — **вендоренная копия** из skills repo (`opencode/plugins/<name>/`), правится только там, в снимок — `vendor-skills.mjs --fix`; остальное в `config/plugins/` и `config/v1/**` — источник здесь. installed `~/.config/opencode/plugins/**` и `~/.config/opencode/v1/**` — только явный выкат. Активные: серверные — `.js`/`.ts`-файлы и каталоги-пакеты (default-export `{ id, setup }`); CLI — только каталоги-пакеты с `package.json → exports["./tui"]` (одиночный `.tsx` V2 не обнаруживает). `v1/` — архив V1-версий (плагины/тулы/команды), V2 его не загружает; что и почему — `v1/README.md` |
| `config/cli.json` | installed `~/.config/opencode/cli.json` (`cp` + `diff -q` = SYNC-OK). Клиентские настройки V2 — theme/keybinds/attention и **список CLI-плагинов** (порядок = порядок загрузки, `-<id>`/`-team.*` отключает, объект `{ package, options }` передаёт опции). Файл добавлен в снимок вместе с `plugins/sidebar-plugins`; `plugins/clear-session` добавлен позже; изменение списка подхватывается только новым запуском opencode |
| `config/themes/*.json` | installed `~/.config/opencode/themes/*.json` (`cp` + `diff -q`). Тема — V2-файл CLI: полное дерево `base` + хотя бы один режим (`light`/`dark`) с полной палитрой `$hue.*` (8 базовых оттенков и 3 алиаса по 9 шагов). Имя = имя файла; выбор — `theme.name` в `cli.json` (глобальная — по имени, проектную `.opencode/themes/` видно только в проекте). Тема без второго режима используется и в нём (`one-dark-pro` — только `dark`). Валидатор — официальный [Theme Tool](https://opencode.ai/theme) (принимает V1/V2 и раскрывает `$hue`-ссылки); живая проверка — `OPENCODE_CONFIG_DIR` с `themes/` + `cli.json` и `opencode --standalone` |
| `config/tools/sync-roles.mjs` | гейт зеркалирования role-assets в хост-агентов: канон — `config/skills/pdca-dotnet/assets/opencode-agents/*.md` (вендоренная копия из skills repo, правится только там), зеркало — `config/agents/*.md`. `bun config/tools/sync-roles.mjs --check` (exit 1 при любом расхождении текста роли, включая frontmatter, permission и тело), `--fix` копирует канон поверх хост-агента. В `config/skills/**` тул не пишет никогда (локальная правка там ловится `vendor-skills --check`); хост-специфичные правки роли — в `agent`-блоке профиля, а не в зеркалируемом файле |
| `config/tools/check-host-contract.mjs` | гейт host-инвариантов этого репозитория — то, что не должно проверяться из skills: брифы `architect`/`coder`/`scout` (иерархия ролей, порядок Evidence→Inner loop→Git, политика внутреннего цикла), маршрутизация в `AGENTS.md`, биндинги профилей (только живые агенты, обязательные `pdca-*`, `provider/model`), совместимость README с контрактом, отсутствие проектной специфики (`nextorm`/`webpdca`/`лейн T…`) вне `v1/` и вендоренных скиллов. `bun config/tools/check-host-contract.mjs` (exit 1 при нарушениях, `--json` для машинного вывода) |
| `config/tools/oc-report/` | два варианта одного отчёта по `opencode.db`: single-file app (`.NET 10`, `#:package nextorm@1.0.9-rc4` + `nextorm.sqlite`) и `oc-report.py` на stdlib с тем же выводом: сессии по моделям, исходы, ошибки провайдеров. Read-only, ничего не пишут. `dotnet run config/tools/oc-report/oc-report.cs -- 3` или `python3 config/tools/oc-report/oc-report.py 3` (окно в днях; `--all`, `--agent`, `--db`); installed `~/.config/opencode/tools/oc-report/` |
| `config/tools/vendor-skills.mjs` | вендоринг/гейт `config/skills/**` и вендоренных `config/plugins/**` из skills repo (`../skills`, env `SKILLS_REPO`). `--check` (exit 1 — снимок правили на месте, 2 — нет источника; печатает `PENDING DEPLOY`, если хост отстал) и `--fix` (копирует источник → снимок и пишет `skills.lock.json` с пином коммита и хешами; отказывается вендорить грязный/незапушенный источник). В хост не пишет никогда |
| `skills.lock.json` | пин коммита skills repo и хеши вендоренных деревьев; пишется только `vendor-skills.mjs --fix`, руками не править |
| `config/AGENTS.md` | installed `~/.config/opencode/AGENTS.md` (`cp` + `diff -q` = SYNC-OK) |
| `config/profiles/*.jsonc` | installed профиль; **синхронизировать только через `config/tools/sync-profiles.mjs`**, не `cp`/`rsync` (иначе installed-правки теряются молча); раздел профилей в README; алиас в `home/.bash_aliases` |
| `config/tools/sync-profiles.mjs` | безопасная синхронизация `config/profiles/*.jsonc` → `~/.config/opencode/profiles/`. Помнит sha256 последнего успешного sync в `~/.local/state/opencode/sync-profiles.json` (для нестандартного `--target` — `<target>/.sync-profiles.json`): `--check` (exit 1 — дрейф, 2 — локальная правка), `--fix` копирует только безопасные файлы, `--fix --force` перезаписывает локальную правку. Если installed разошёлся с последним sync, печатает diff `agent`-ролей и отказывается копировать — так был бы пойман откат Sol на `opencode/*` 18.10. Источник по умолчанию — `config/profiles` рядом со скриптом, target — `$OPENCODE_CONFIG_DIR`/`~/.config/opencode` |
| `config/skills-keep.txt` | курируемый список always-on dotnet-скиллов профиля `deepseek`; installed `~/.config/opencode/skills-keep.txt`. Регаются только они (симлинки в `~/.config/opencode/skills-deepseek-curated` — это `skills.paths` профиля); остальные скиллы пака остаются в `~/.config/opencode/skills-deepseek` (opencode их не метёт → описания не стоят контекста) и читаются по требованию напрямую. Применение — `bun ~/.config/opencode/tools/curate-skills.mjs` (`--check` = exit 1 при дрейфе, `--fix` = пересобрать симлинки); перезапуск opencode обязателен |
| `config/tools/*` | installed `~/.config/opencode/tools/*`; README |
| `config/superpowers-skills-keep.txt` | курируемый список superpowers-скиллов; installed `~/.config/opencode/superpowers-skills-keep.txt`. Регается только он (симлинки в `~/.config/opencode/superpowers-skills-curated`); остальные скиллы плагина не метутся и читаются по требованию из `<plugin>/node_modules/superpowers/skills/<name>/SKILL.md`. `using-superpowers` в списке **не держать**: bootstrap плагин читает из полного пака и инъектит как раньше (см. строку про `patch-superpowers.mjs`). Применение — `bun ~/.config/opencode/tools/curate-skills.mjs --fix --pack superpowers`; перезапуск opencode обязателен |
| `config/tools/curate-skills.mjs` | генератор/гейт curated-наборов скиллов по keep-list (`dotnet` → `skills-keep.txt`, `superpowers` → `superpowers-skills-keep.txt`): `--check` (exit 1 при дрейфе), `--fix` (создать/починить симлинки, убрать лишние), `--pack dotnet\|superpowers` (по умолчанию оба). Только симлинки, паки не трогаются |
| `config/tools/patch-superpowers.mjs` | `cp` в installed + `node ~/.config/opencode/tools/patch-superpowers.mjs` (идемпотентно, две независимые правки). (1) bootstrap не грузится в primary из skip-листа (по умолчанию `architect`; override — `SUPERPOWERS_BOOTSTRAP_SKIP_AGENTS="a,b"`). (2) сайты регистрации скиллов (V1 config-hook + V2 setup) переводятся на `~/.config/opencode/superpowers-skills-curated` (fallback — полный пак), сам bootstrap продолжает читаться из полного пака. Патч применяется ко **всем** найденным копиям плагина: V2 ставит git-плагины в `~/.cache/opencode/npm/<slug>/<stamp>/node_modules/<pkg>`, старый (V1) инсталл — в `~/.cache/opencode/packages/<spec>/node_modules/<pkg>`; патчить один `packages/` недостаточно — живая V2-копия остаётся с полным паком скиллов. **Перезапускать после любого обновления/переустановки плагина superpowers** |
| `home/.bash_aliases` | `~/.bash_aliases`; `bash -n` |
| `home/.local/bin/clean-stale-dotnet-binobj.py` + `home/.config/systemd/user/clean-stale-dotnet-binobj.{service,timer}` | installed в `~/.local/bin/` и `~/.config/systemd/user/` (`cp` + `systemctl --user daemon-reload && systemctl --user enable --now clean-stale-dotnet-binobj.timer`). Скрипт удаляет только `bin`/`obj`, у которых в родителе лежит `*.csproj`/`*.fsproj`/`*.vbproj` (чужие `bin` — Rust `src/bin`, JS в `node_modules` — не трогает) и внутри ничего не менялось >3 дней (по умолчанию; `--days`, `--root`, `--dry-run`). Лог — `journalctl --user -u clean-stale-dotnet-binobj`; проверка — `python3 -m py_compile` + `--dry-run` |
| переименование скилла/агента/профиля | старый `rg`-ом в репозитории и в installed; `OPENCODE_CONFIG=… opencode debug skill\|agent\|config` |

Проверка после правки профиля (выкат — только когда он разрешён, см. ниже):
`bun config/tools/sync-profiles.mjs --check` (exit 1 — дрейф, 2 — локальная правка хоста).
`--fix` **пишет в хост** — это и есть выкат, запускать только по явной просьбе. Если менялся
скилл/агент/профиль — `opencode debug …` из нужного профиля. Перезапуск для профиля **не нужен**:
живой сервис вотчит файл конфига, запись сама поднимает перезагрузку (`watcher stopped` →
`config.updated` / `provider.updated` / `model.updated` в `opencode.log`), и привязки ролей
видны сразу — проверка `opencode api get /api/agent` (живой сервис, а не новый процесс).
`opencode reload` — запасной путь, если события не пришли (сервис офлайн, правка мимо watcher).
**Модель уже открытой сессии остаётся прежней** — её меняет `/models`.

## Выкат в хост (только явно)

Ничто в этом репозитории не раскатывается в `~/.config/opencode` автоматически: ни коммит,
ни пуш, ни `vendor-skills`, ни тесты. Выкат — отдельное действие по просьбе пользователя,
после того как снимок закоммичен и запушен. Перед выкатом:

```bash
bun config/tools/vendor-skills.mjs --check   # скиллы/плагины: снимок == skills repo
bun config/tools/sync-roles.mjs --check      # ассеты ролей
bun config/tools/check-host-contract.mjs     # host-инварианты: брифы, AGENTS.md, профили, README
```

Затем — команды из §Восстановление. Отставший хост — норма (`PENDING DEPLOY` в выводе
`vendor-skills --check`); расхождение снимка с источником — нет (exit 1).

После выката должны быть зелёными `bun config/tools/vendor-skills.mjs --check` (снимок ==
источник == хост), `bun config/tools/sync-roles.mjs --check` и
`bun config/tools/sync-profiles.mjs --check` (0 drift), а `opencode debug agents` — показывать
актуальный список агентов и их `permissions`.

## Восстановление

```bash
# ВЫКАТ: выполнять явно, по просьбе, после коммита/пуша снимка.
# 1) посмотреть, что изменится, и что исчезло бы из хоста:
rsync -a -n -i config/ ~/.config/opencode/ --exclude node_modules --exclude /profiles/
# 2) конфиг opencode — БЕЗ --delete. В хосте есть файлы, которых нет в снимке, и
#    --delete снесёт их: secrets.env, service.json, package-lock.json, .gitignore,
#    plugins/sidebar-plugins/, skills-backups/, pdca-backups/, *-curated/, tests/.
rsync -a config/ ~/.config/opencode/ --exclude node_modules --exclude /profiles/
# 3) файлы, удалённые из снимка (имён нет в выводе шага 1 как «only in host» —
#    их надо убрать в хосте явно), например мёртвые роли и удалённые скиллы:
rm -f ~/.config/opencode/agents/{planner,check,escalate,security-auditor}.md
rm -rf ~/.config/opencode/skills/pdca-entry
rm -rf ~/.config/opencode/plugins/pdca-handoff
# перенесены в skills-gp / удалены из общего набора:
rm -rf ~/.config/opencode/skills/habr-article
rm -rf ~/.agents/skills/analyzing-dotnet-performance ~/.agents/skills/microbenchmarking ~/.agents/skills/slidev ~/.agents/skills/copy-editing
rm -rf ~/.config/opencode/skills-deepseek/{humanizer,humanizer-ru,writing-guru}
# перенесены в глобальный ~/.agents/skills (skill-creator был в паке и в curated,
# writing-for-agents — в skills-gp):
rm -rf ~/.config/opencode/skills-deepseek/skill-creator
rm -rf ~/.config/opencode/skills-deepseek/bro
rm -f  ~/.config/opencode/skills-deepseek-curated/skill-creator
rm -rf ~/.config/opencode/skills-gp/writing-for-agents
# 3a) внутри каталога скилла — точное зеркало снимка (rsync с --delete только по
#     конкретному скиллу: уносит старые тесты/файлы, которых больше нет в источнике):
for s in pdca pdca-coder pdca-collection pdca-dotnet pdca-incremental; do
  rsync -a --delete "config/skills/$s/" "$HOME/.config/opencode/skills/$s/"
done
# 4) профили — только через guard (правки в хосте он не затирает молча):
bun config/tools/sync-profiles.mjs --fix

# скиллы агентов
rsync -a dot-agents/ ~/.agents/

# bash: только aliases; ~/.bashrc — настройка машины (не выкатывается),
# он должен подключать ~/.bash_aliases
cp home/.bash_aliases ~/

# ежедневная чистка bin/obj .NET-проектов под ~/sources (systemd user timer, 04:00)
mkdir -p ~/.local/bin ~/.config/systemd/user
cp home/.local/bin/clean-stale-dotnet-binobj.py ~/.local/bin/
chmod +x ~/.local/bin/clean-stale-dotnet-binobj.py
cp home/.config/systemd/user/clean-stale-dotnet-binobj.service \
   home/.config/systemd/user/clean-stale-dotnet-binobj.timer \
   ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now clean-stale-dotnet-binobj.timer

# память MCP
mkdir -p ~/.local/share/opencode
cp data/memory.json ~/.local/share/opencode/memory.json

# зависимости плагинов
cd ~/.config/opencode && npm install
# патч superpowers (после каждого обновления плагина): bootstrap-skip в `architect`
# + регистрация только curated-скиллов (superpowers-skills-curated)
node ~/.config/opencode/tools/patch-superpowers.mjs
# curated-наборы скиллов (dotnet + superpowers)
bun ~/.config/opencode/tools/curate-skills.mjs --fix

# codegraph (MCP): prebuilt-бинарник требует glibc 2.38+, здесь glibc 2.35,
# поэтому собираем из исходников под системный glibc:
git clone --depth 1 https://github.com/sdsrss/code-graph-mcp /tmp/code-graph-mcp
cd /tmp/code-graph-mcp && cargo build --release -j 4
mkdir -p ~/.local/share/code-graph/bin
cp target/release/code-graph-mcp ~/.local/share/code-graph/bin/
```

В профиле проверьте MCP-сервер `codegraph` (`code-graph-mcp serve`) и в
`opencode plugin list` — что OpenCode обнаружил `soft-factory`.

### Закрепите профиль `ds` за общим сервером

Общий сервер читает профиль при запуске, а не отдельно для каждой сессии.
Без сохранённого `OPENCODE_CONFIG` он наследует его от запустившего клиента.
`oc-gp` с `--standalone` остаётся на своём сервере; его профиль не нужно
записывать в настройки общего сервера.

1. После синхронизации профилей проверьте, что
   `~/.config/opencode/profiles/deepseek.jsonc` существует. Дождитесь завершения
   активных задач OpenCode: изменение настройки остановит общий сервер.
2. В обычном терминале однократно закрепите профиль за общим сервером:

   ```bash
   opencode service set env OPENCODE_CONFIG \
     "$HOME/.config/opencode/profiles/deepseek.jsonc"
   ```

3. Проверьте значение командой `opencode service get env OPENCODE_CONFIG`.
   Она должна вывести путь к `deepseek.jsonc`.
4. Запустите `oc-ds`. Он поднимет общий сервер с сохранённым профилем.

## Секреты (создать вручную, в репо не лежат)

- `~/.config/opencode/secrets.env`:
  ```bash
  export DEEPSEEK_API_KEY=...
  ```
- `~/.local/share/opencode/auth.json` — учётные данные провайдеров opencode.

## Зависимости

- Windows Terminal (для заголовка вкладки), `powershell.exe` доступен из WSL.
- `~/.local/share/code-graph/bin/code-graph-mcp` — codegraph, собранный из исходников под системный glibc 2.35 (prebuilt требует 2.38+); для пересборки нужен Rust-тулчейн (`cargo`).
- `~/.bun/bin/bun`, `~/.dotnet/tools/roslyn-language-server` (только V1) — абсолютные пути в конфигах завязаны на эту машину.
