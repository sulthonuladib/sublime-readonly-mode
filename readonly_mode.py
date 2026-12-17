"""ReadOnlyMode: a reading mode for Sublime Text 4.

Locks views against edits, optionally switches on reading-friendly view
settings, and enables less/vim-style navigation keys while a view is locked.
"""

import fnmatch
import os

import sublime
import sublime_plugin

SETTINGS_FILE = "ReadOnlyMode.sublime-settings"

# View-local setting keys owned by this plugin.
FLAG = "readonly_mode"                # True while the plugin has locked the view
KEYS = "readonly_mode_keys"           # True when reading keys are active (keymap context)
REASON = "readonly_mode_reason"       # "manual", "auto" or "global"
SAVED = "readonly_mode_saved"         # original values of overridden view settings
DISMISSED = "readonly_mode_dismissed" # user unlocked an auto-locked view; don't relock it
STATUS_KEY = "readonly_mode"

# Text commands that edit the buffer: used only to show a hint when blocked.
EDIT_COMMANDS = {
    "insert", "insert_snippet", "left_delete", "right_delete", "delete_word",
    "paste", "paste_and_indent", "cut", "undo", "redo", "reindent", "indent",
    "unindent", "toggle_comment", "swap_line_up", "swap_line_down",
    "duplicate_line", "join_lines", "transpose", "upper_case", "lower_case",
    "title_case", "swap_case", "run_macro_file", "commit_completion",
}

def settings():
    return sublime.load_settings(SETTINGS_FILE)


def is_text_view(view):
    return view is not None and view.is_valid() and not view.settings().get("is_widget")


def is_locked(view):
    return bool(view.settings().get(FLAG))


def all_views():
    for window in sublime.windows():
        for view in window.views():
            yield view


# --------------------------------------------------------------------------
# Lock / unlock


def lock(view, reason="manual"):
    if not is_text_view(view):
        return
    vs = view.settings()
    if vs.get(FLAG):
        return
    vs.set(FLAG, True)
    vs.set(REASON, reason)
    vs.erase(DISMISSED)
    view.set_read_only(True)
    apply_reading_settings(view)
    vs.set(KEYS, bool(settings().get("reading_keys", True)))
    update_status(view)


def unlock(view):
    if not is_text_view(view):
        return
    vs = view.settings()
    was_auto = vs.get(REASON) in ("auto", "global")
    restore_reading_settings(view)
    view.set_read_only(False)
    for key in (FLAG, KEYS, REASON):
        vs.erase(key)
    if was_auto:
        vs.set(DISMISSED, True)
    update_status(view)


def apply_reading_settings(view):
    overrides = settings().get("reading_view_settings", {}) or {}
    vs = view.settings()
    saved = {}
    for key, value in overrides.items():
        saved[key] = vs.get(key)
        vs.set(key, value)
    vs.set(SAVED, saved)


def restore_reading_settings(view):
    vs = view.settings()
    saved = vs.get(SAVED) or {}
    for key, value in saved.items():
        if value is None:
            vs.erase(key)
        else:
            vs.set(key, value)
    vs.erase(SAVED)


def update_status(view):
    if is_locked(view) and settings().get("show_status", True):
        view.set_status(STATUS_KEY, settings().get("status_text", "READ-ONLY"))
    else:
        view.erase_status(STATUS_KEY)


# --------------------------------------------------------------------------
# Automatic rules


def _norm(path):
    return path.replace("\\", "/")


def auto_reason(view):
    """Return why this view should be locked automatically, or None."""
    s = settings()
    path = view.file_name()
    if not path:
        # New, unsaved tabs stay editable.
        return None
    if s.get("readonly_all", False):
        return "global"
    norm = _norm(path)

    for pattern in s.get("auto_readonly_patterns", []) or []:
        if fnmatch.fnmatch(norm, _norm(pattern)):
            return "auto"

    if s.get("auto_readonly_unwritable", True):
        if os.path.exists(path) and not os.access(path, os.W_OK):
            return "auto"

    if s.get("auto_readonly_outside_project", False):
        window = view.window()
        folders = window.folders() if window else []
        if folders:
            real = os.path.realpath(path)
            inside = any(
                real == f or real.startswith(f.rstrip(os.sep) + os.sep)
                for f in (os.path.realpath(x) for x in folders)
            )
            if not inside:
                return "auto"

    return None


def apply_rules(view):
    if not is_text_view(view) or is_locked(view):
        return
    if view.settings().get(DISMISSED):
        return
    reason = auto_reason(view)
    if reason:
        lock(view, reason)


def refresh_all():
    lock_all = settings().get("readonly_all", False)
    for view in all_views():
        if is_locked(view) and view.settings().get(REASON) == "global" and not lock_all:
            unlock(view)
            view.settings().erase(DISMISSED)
        elif is_locked(view):
            update_status(view)
            # Keymap context follows the current setting.
            view.settings().set(KEYS, bool(settings().get("reading_keys", True)))
        else:
            apply_rules(view)


def plugin_loaded():
    s = settings()
    s.clear_on_change("readonly_mode")
    s.add_on_change("readonly_mode", refresh_all)
    for view in all_views():
        if is_locked(view):
            # Restore state from a previous session.
            view.set_read_only(True)
    refresh_all()


def plugin_unloaded():
    settings().clear_on_change("readonly_mode")


# --------------------------------------------------------------------------
# Commands


class ReadonlyModeToggleCommand(sublime_plugin.TextCommand):
    """Toggle read-only mode for the current view."""

    def run(self, edit):
        view = self.view
        if is_locked(view) or view.is_read_only():
            unlock(view)
            sublime.status_message("Read-only mode off")
        else:
            lock(view, "manual")
            sublime.status_message("Read-only mode on")

    def is_checked(self):
        return is_locked(self.view)

    def is_enabled(self):
        return is_text_view(self.view)


class ReadonlyModeEnableCommand(sublime_plugin.TextCommand):
    def run(self, edit):
        lock(self.view, "manual")

    def is_enabled(self):
        return is_text_view(self.view) and not is_locked(self.view)


class ReadonlyModeDisableCommand(sublime_plugin.TextCommand):
    def run(self, edit):
        unlock(self.view)

    def is_enabled(self):
        return is_text_view(self.view) and (is_locked(self.view) or self.view.is_read_only())


class ReadonlyModeToggleGlobalCommand(sublime_plugin.ApplicationCommand):
    """Open every file read-only (the "readonly_all" setting, saved across restarts)."""

    def run(self):
        s = settings()
        on = not s.get("readonly_all", False)
        if on:
            for view in all_views():
                view.settings().erase(DISMISSED)
        s.set("readonly_all", on)  # triggers refresh_all
        sublime.save_settings(SETTINGS_FILE)
        refresh_all()
        sublime.status_message("Read-only for all files " + ("on" if on else "off"))

    def is_checked(self):
        return bool(settings().get("readonly_all", False))


class ReadonlyModeScrollCommand(sublime_plugin.TextCommand):
    """Scroll the viewport by lines and/or pages, dragging the caret along."""

    def run(self, edit, lines=0, pages=0.0):
        view = self.view
        x, y = view.viewport_position()
        _, height = view.viewport_extent()
        _, layout_h = view.layout_extent()
        line_h = view.line_height()

        dy = lines * line_h + pages * height
        if view.settings().get("scroll_past_end"):
            max_y = max(0.0, layout_h - line_h)
        else:
            max_y = max(0.0, layout_h - height)
        new_y = min(max(0.0, y + dy), max_y)

        animate = bool(settings().get("animate_page_scroll", True)) and pages != 0
        view.set_viewport_position((x, new_y), animate)

        # Keep the caret on screen so find, bookmarks, etc. start from here.
        if settings().get("caret_follows_scroll", True):
            top = view.layout_to_text((x, new_y + line_h))
            bottom = view.layout_to_text((x, new_y + height - line_h))
            sel = view.sel()
            caret = sel[0].b if len(sel) else 0
            if not (top <= caret <= bottom):
                target = view.line(top if caret < top else bottom).begin()
                sel.clear()
                sel.add(sublime.Region(target))


# --------------------------------------------------------------------------
# Events


class ReadonlyModeListener(sublime_plugin.EventListener):
    def on_load(self, view):
        apply_rules(view)

    def on_activated(self, view):
        # Catches views that existed before the plugin loaded or were cloned.
        apply_rules(view)
        if is_locked(view):
            update_status(view)

    def on_post_save(self, view):
        # A save-as may move a file into or out of a locked location.
        apply_rules(view)

    def on_text_command(self, view, command_name, args):
        if is_locked(view) and command_name in EDIT_COMMANDS:
            if settings().get("show_edit_hint", True):
                sublime.status_message(
                    "Read-only mode: run 'Read-Only Mode: Toggle' (or press i) to edit")
        return None
