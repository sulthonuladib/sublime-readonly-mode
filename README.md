# ReadOnlyMode

A reading mode for Sublime Text 4. It locks files so you can't edit them by accident
and adds `less`/vim-style keys for moving around while you read.

## Installation

Clone into your Sublime Text `Packages` folder. The folder must be called `ReadOnlyMode`.

**Linux**
```sh
git clone https://github.com/sulthonuladib/sublime-readonly-mode.git ~/.config/sublime-text/Packages/ReadOnlyMode
```

**macOS**
```sh
git clone https://github.com/sulthonuladib/sublime-readonly-mode.git ~/Library/Application\ Support/Sublime\ Text/Packages/ReadOnlyMode
```

**Windows (PowerShell)**
```powershell
git clone https://github.com/sulthonuladib/sublime-readonly-mode.git "$env:APPDATA\Sublime Text\Packages\ReadOnlyMode"
```

You don't need to restart: Sublime loads the plugin straight away.
Not sure where your Packages folder is? Use *Preferences → Browse Packages…*.

To update, run `git pull` in that folder. To uninstall, delete the folder.

## Usage

| What | How |
|---|---|
| Lock or unlock the current file | `Ctrl+Alt+R` (`Cmd+Alt+R` on macOS), or right-click → **Read-Only Mode** |
| Lock every file | Command Palette → **Read-Only Mode: Toggle All Files** |
| Settings | Command Palette → **Preferences: Read-Only Mode Settings** |

The status bar shows `READ-ONLY` while a file is locked.

### Reading keys

These only work while a file is locked:

| Key | Action |
|---|---|
| `j` / `k` | scroll down / up one line |
| `d` / `u` | scroll down / up half a page |
| `space` / `b` | scroll down / up a full page |
| `g g` / `G` | jump to top / bottom |
| `/` then `n` / `N` | search, then next / previous match |
| `m`, `'` / `"` | set a bookmark, then next / previous bookmark |
| `z z` | center the current line |
| `i` | unlock the file and start editing |

## Settings

| Setting | Default | What it does |
|---|---|---|
| `readonly_all` | `false` | Open every file read-only (new, unsaved tabs stay editable) |
| `auto_readonly_patterns` | `node_modules`, `.git`, lock files, … | Open matching files read-only |
| `auto_readonly_unwritable` | `true` | Open files you can't write to read-only |
| `auto_readonly_outside_project` | `false` | Open files outside your project folders read-only |
| `reading_keys` | `true` | Turn the reading keys on or off |
| `reading_view_settings` | extra line spacing | View settings applied while a file is locked, e.g. `"word_wrap": true`, `"font_size": 13` |

If you unlock a file that was locked automatically, it stays unlocked until you close it.
