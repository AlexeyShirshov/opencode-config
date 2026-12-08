# Herdr: личный конфиг и локальные плагины

Исходник кастомных настроек Herdr TUI и локальных плагинов. Живые копии лежат
в `~/.config/herdr/`; выкат — только вручную, через `./install.sh` или команды
ниже.

## Что внутри

- `config.toml` — тема `one-dark` и её кастомные цвета (`sidebar_bg` и
  `panel_bg` = `#21252b`, под панели OpenCode One Dark Pro), биндинги
  `next_agent`/`previous_agent`, команда открытия TTT, правый статус таб-бара
  (`workspace-size`) и строки сайдбара для агентов и пространств.
- `plugins/workspace-size/` — локальный плагин `local.workspace-size`:
  считает `du` по воркспейсам и RAM/CPU агентов. Плагин линкуется прямо из
  этого каталога, поэтому правки в `usage.py` подхватываются после
  `herdr server reload-config` (или перезапуска соответствующей команды).
- `../config/herdr/` — отдельный TUI-плагин OpenCode
  `opencode.herdr.session` (восстановление профиля и сессии OpenCode в Herdr).
  Он выкатывается в `~/.config/opencode/herdr/` и к настройкам самого Herdr
  не относится.

`plugins.json` в `~/.config/herdr/` генерируется `herdr plugin link` — руками
его не правим.

## Установка / выкат

```bash
cd ~/sources/opencode-config/herdr
./install.sh
```

Или вручную:

```bash
install -Dm0644 config.toml ~/.config/herdr/config.toml
herdr plugin unlink local.workspace-size   # если уже слинкован
herdr plugin link ~/sources/opencode-config/herdr/plugins/workspace-size
herdr server reload-config
```

Проверка:

```bash
herdr config check
herdr plugin list
python3 plugins/workspace-size/usage.py host-status
```

## Зависимости и нюансы

- Команда `prefix+shift+e` открывает редактор через плагин `ttt.editor`
  (ставится из GitHub: `herdr plugin install eugenioenko/ttt/herdr-plugin`).
  Если плагина нет — уберите `[[keys.command]]` из `config.toml`.
- Пути в `config.toml` для `workspace-size` привязаны к этому клону:
  `$HOME/sources/opencode-config/herdr/plugins/workspace-size/usage.py`.
  Если клон переедет, поправьте пути и перелинкуйте плагин.
- Плагин `workspace-size` рассчитан на Linux (`/proc`, `du`) и Herdr ≥ 0.9.5.
- Для восстановления сессий OpenCode интеграция из `config/herdr` полагается
  на `session.resume_agents_on_restore = true`; в Herdr это значение по
  умолчанию, поэтому в `config.toml` его нет.
