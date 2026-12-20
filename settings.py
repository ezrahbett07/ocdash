import os
import json

CONFIG_DIR = os.path.expanduser("~/.config/ocdash")
CONFIG_FILE = os.path.join(CONFIG_DIR, "settings.json")

DEFAULTS = {
    "sort_field": "time_updated",
    "sort_desc": True,
    "project_filter": None,
    "show_subagents": False,
    "window_geometry": "1100x650",
}


class Settings:
    def __init__(self):
        self._data = dict(DEFAULTS)
        self.load()

    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        self._data[key] = value
        self.save()

    def load(self):
        if not os.path.exists(CONFIG_FILE):
            return
        try:
            with open(CONFIG_FILE, "r") as f:
                saved = json.load(f)
            self._data.update(saved)
        except (json.JSONDecodeError, OSError):
            pass

    def save(self):
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_FILE, "w") as f:
            json.dump(self._data, f, indent=2)
