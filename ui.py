import os
import subprocess
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timezone, timedelta
from db import SessionDB

APP_NAME = "ocdash"
TIMEZONE = timezone(timedelta(hours=3))

SORT_LABELS = {
    "time_updated": "Last Updated",
    "time_created": "Created Date",
}
SORT_FIELDS_REVERSE = {v: k for k, v in SORT_LABELS.items()}


def fmt_time(ts_ms):
    if not ts_ms:
        return ""
    dt = datetime.fromtimestamp(ts_ms / 1000, tz=TIMEZONE)
    now = datetime.now(tz=TIMEZONE)
    if dt.date() == now.date():
        return dt.strftime("%I:%M %p").lstrip("0")
    return dt.strftime("%b %d, %I:%M %p").lstrip("0")


def fmt_cost(cost):
    if cost:
        return f"${cost:.4f}"
    return "-"


class Dashboard:
    def __init__(self, db=None, settings=None):
        self.db = db or SessionDB()
        self.settings = settings
        self.sessions = []
        self.selected_id = None

        self.win = tk.Tk()
        self.win.title(f"{APP_NAME} \u2014 opencode Session Dashboard")
        geom = self.settings.get("window_geometry", "1100x650") if self.settings else "1100x650"
        self.win.geometry(geom)
        self.win.minsize(900, 500)

        self._setup_style()
        self._build_ui()
        self._load_settings_to_ui()
        self.refresh()

    def _setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview.Heading", font=("", 10, "bold"))
        style.configure("Treeview", rowheight=26, font=("", 9))

    def _build_ui(self):
        top = ttk.Frame(self.win)
        top.pack(fill="x", padx=10, pady=(10, 0))

        ttk.Label(top, text=APP_NAME,
                  font=("", 14, "bold")).pack(side="left")

        self.subagent_var = tk.BooleanVar(value=False)
        subagent_cb = ttk.Checkbutton(top, text="Show Subagents",
                                       variable=self.subagent_var,
                                       command=self._on_subagent_toggle)
        subagent_cb.pack(side="right", padx=(10, 0))

        sort_frame = ttk.Frame(top)
        sort_frame.pack(side="right", padx=(10, 0))

        self.sort_dir_var = tk.StringVar(value="\u25bc")
        sort_dir_btn = ttk.Button(sort_frame, textvariable=self.sort_dir_var,
                                   width=2, command=self._toggle_sort_dir)
        sort_dir_btn.pack(side="right")

        self.sort_var = tk.StringVar()
        sort_values = list(SORT_LABELS.values())
        self.sort_combo = ttk.Combobox(sort_frame, textvariable=self.sort_var,
                                        values=sort_values, state="readonly",
                                        width=15)
        self.sort_combo.pack(side="right", padx=(0, 5))
        self.sort_combo.bind("<<ComboboxSelected>>", self._on_sort_change)

        ttk.Label(sort_frame, text="Sort:").pack(side="right")

        self.project_var = tk.StringVar()
        projects = ["All Projects"] + self.db.get_projects()
        self.project_combo = ttk.Combobox(top, textvariable=self.project_var,
                                           values=projects, state="readonly",
                                           width=25)
        self.project_combo.pack(side="right", padx=(10, 0))
        self.project_combo.bind("<<ComboboxSelected>>", self._on_project_change)

        ttk.Label(top, text="Project:").pack(side="right", padx=(10, 0))

        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *_: self.refresh())
        search_entry = ttk.Entry(top, textvariable=self.search_var,
                                  width=30, font=("", 10))
        search_entry.pack(side="right", padx=(5, 0))
        ttk.Label(top, text="Search:").pack(side="right")

        panes = ttk.PanedWindow(self.win, orient="horizontal")
        panes.pack(fill="both", expand=True, padx=10, pady=10)

        left = ttk.Frame(panes)
        panes.add(left, weight=3)

        cols = ("#", "Title", "Updated", "Cost", "Tokens")
        self.tree = ttk.Treeview(left, columns=cols, show="headings",
                                  selectmode="browse")
        self.tree.heading("#", text="#")
        self.tree.heading("Title", text="Title",
                          command=lambda: self._on_heading_click("time_created"))
        self.tree.heading("Updated", text="Updated",
                          command=lambda: self._on_heading_click("time_updated"))
        self.tree.heading("Cost", text="Cost")
        self.tree.heading("Tokens", text="Tokens")
        self.tree.column("#", width=35, anchor="center", stretch=False)
        self.tree.column("Title", width=350)
        self.tree.column("Updated", width=140)
        self.tree.column("Cost", width=90, anchor="e")
        self.tree.column("Tokens", width=100, anchor="e")

        scroll = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        right = ttk.Frame(panes, width=320)
        panes.add(right, weight=1)
        self._build_detail_panel(right)

        status = ttk.Frame(self.win)
        status.pack(fill="x", padx=10, pady=(0, 10))
        self.status_label = ttk.Label(status, text="", font=("", 9))
        self.status_label.pack(side="left")

        self.win.protocol("WM_DELETE_WINDOW", self._on_close)

    def _on_sort_change(self, _event=None):
        label = self.sort_var.get()
        field = SORT_FIELDS_REVERSE.get(label, "time_updated")
        if self.settings:
            self.settings.set("sort_field", field)
        self.refresh()

    def _toggle_sort_dir(self):
        current = self.settings.get("sort_desc", True) if self.settings else True
        new_val = not current
        if self.settings:
            self.settings.set("sort_desc", new_val)
        self.sort_dir_var.set("\u25bc" if new_val else "\u25b2")
        self.refresh()

    def _on_project_change(self, _event=None):
        label = self.project_var.get()
        project = None if label == "All Projects" else label
        if self.settings:
            self.settings.set("project_filter", project)
        self.refresh()

    def _on_subagent_toggle(self):
        if self.settings:
            self.settings.set("show_subagents", self.subagent_var.get())
        self.refresh()

    def _on_heading_click(self, field):
        current_field = self.settings.get("sort_field", "time_updated") if self.settings else "time_updated"
        if current_field == field:
            new_desc = not (self.settings.get("sort_desc", True) if self.settings else True)
        else:
            new_desc = True
        if self.settings:
            self.settings.set("sort_field", field)
            self.settings.set("sort_desc", new_desc)
        self.sort_combo.set(SORT_LABELS.get(field, "Last Updated"))
        self.sort_dir_var.set("\u25bc" if new_desc else "\u25b2")
        self.refresh()

    def _load_settings_to_ui(self):
        if not self.settings:
            self.sort_combo.set("Last Updated")
            self.sort_dir_var.set("\u25bc")
            self.project_combo.set("All Projects")
            return
        field = self.settings.get("sort_field", "time_updated")
        self.sort_combo.set(SORT_LABELS.get(field, "Last Updated"))
        desc = self.settings.get("sort_desc", True)
        self.sort_dir_var.set("\u25bc" if desc else "\u25b2")
        project = self.settings.get("project_filter")
        self.project_combo.set(project if project else "All Projects")
        self.subagent_var.set(self.settings.get("show_subagents", False))

    def _build_detail_panel(self, parent):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Session Details",
                  font=("", 12, "bold")).pack(anchor="w", pady=(0, 10))

        self.detail_labels = {}
        for field in ("Title:", "Session ID:", "Created:", "Updated:",
                       "Cost:", "Tokens In:", "Tokens Out:", "Agent:"):
            f = ttk.Frame(frame)
            f.pack(fill="x", pady=2)
            ttk.Label(f, text=field, width=13, anchor="e").pack(side="left")
            lbl = ttk.Label(f, text="", anchor="w")
            lbl.pack(side="left", padx=(5, 0))
            self.detail_labels[field] = lbl

        ttk.Separator(frame).pack(fill="x", pady=10)

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x", pady=5)
        self.resume_btn = ttk.Button(btn_frame, text="Resume", command=self.resume)
        self.resume_btn.pack(side="left", padx=(0, 5))
        self.export_btn = ttk.Button(btn_frame, text="Export", command=self.export_session)
        self.export_btn.pack(side="left", padx=5)
        self.delete_btn = ttk.Button(btn_frame, text="Delete", command=self.delete_session)
        self.delete_btn.pack(side="left", padx=5)
        self.copy_cmd_btn = ttk.Button(btn_frame, text="Copy Command", command=self.copy_command)
        self.copy_cmd_btn.pack(side="left", padx=5)
        self.skip_resume_btn = ttk.Button(btn_frame, text="Skip Resume", command=self.skip_resume)
        self.skip_resume_btn.pack(side="left", padx=5)

    def get_sessions(self, search="", sort_field="time_updated",
                     sort_desc=True, project=None, show_subagents=False):
        try:
            return self.db.get_sessions(search, sort_field, sort_desc, project, show_subagents)
        except sqlite3.OperationalError as e:
            messagebox.showerror("Database Error",
                                  f"Could not read session database.\n\n"
                                  f"Path: {self.db.db_path}\nError: {e}")
            return []

    def refresh(self):
        search = self.search_var.get().strip()
        sort_field = "time_updated"
        sort_desc = True
        project = None
        show_subagents = False
        if self.settings:
            sort_field = self.settings.get("sort_field", "time_updated")
            sort_desc = self.settings.get("sort_desc", True)
            project = self.settings.get("project_filter")
            show_subagents = self.settings.get("show_subagents", False)

        sessions = self.get_sessions(search, sort_field, sort_desc, project, show_subagents)

        for row in self.tree.get_children():
            self.tree.delete(row)

        self.sessions = sessions
        for i, (sid, title, tc, tu, cost, ti, to_, agent, directory) in enumerate(sessions, 1):
            title_trunc = (title[:60] + "...") if len(title) > 63 else title
            self.tree.insert("", "end", iid=sid, values=(
                i, title_trunc, fmt_time(tu), fmt_cost(cost),
                f"{ti or 0:,} / {to_ or 0:,}" if ti else "-"
            ))

        total_cost = sum(s[4] or 0 for s in sessions)
        total_ti = sum(s[5] or 0 for s in sessions)
        total_to = sum(s[6] or 0 for s in sessions)
        self.status_label.configure(
            text=f"{len(sessions)} sessions  |  "
                 f"Total cost: ${total_cost:.4f}  |  "
                 f"Tokens: {total_ti:,} in / {total_to:,} out")

        if not sessions:
            for lbl in self.detail_labels.values():
                lbl.configure(text="")
            self.selected_id = None

    def on_select(self, _=None):
        sel = self.tree.selection()
        if not sel:
            return
        sid = sel[0]
        self.selected_id = sid
        for s in self.sessions:
            if s[0] == sid:
                _, title, tc, tu, cost, ti, to_, agent, directory = s
                self.detail_labels["Title:"].configure(text=title)
                self.detail_labels["Session ID:"].configure(text=sid)
                self.detail_labels["Created:"].configure(text=fmt_time(tc))
                self.detail_labels["Updated:"].configure(text=fmt_time(tu))
                self.detail_labels["Cost:"].configure(text=fmt_cost(cost))
                self.detail_labels["Tokens In:"].configure(text=f"{ti or 0:,}")
                self.detail_labels["Tokens Out:"].configure(text=f"{to_ or 0:,}")
                self.detail_labels["Agent:"].configure(text=agent or "default")
                break

    @staticmethod
    def _format_opencode_launch_error(exc, action="start"):
        message = str(exc)
        win_error = getattr(exc, "winerror", None)
        if win_error == 4551 or "Application Control policy" in message:
            return (
                "Windows blocked the opencode executable with an Application Control policy "
                "(AppLocker / WDAC / other policy).\n\n"
                "Please allow the official opencode binary to run, or ask your administrator "
                "to approve it before retrying."
            )
        if isinstance(exc, FileNotFoundError):
            return "opencode binary not found in PATH."
        if isinstance(exc, PermissionError):
            return f"opencode could not be launched because of a permissions error: {message}"
        return f"Failed to {action} opencode: {message}"

    def _run_opencode(self, args, *, capture_output=False):
        try:
            return subprocess.run(args, env=os.environ.copy(), capture_output=capture_output, text=True)
        except OSError as exc:
            raise RuntimeError(self._format_opencode_launch_error(exc, "launch")) from exc

    def resume(self):
        if not self.selected_id:
            messagebox.showwarning("No Selection", "Select a session first.")
            return
        self.win.withdraw()
        try:
            self._run_opencode(["opencode", "--session", self.selected_id])
        except RuntimeError as exc:
            messagebox.showerror("Error", str(exc))
        finally:
            self.win.deiconify()

    def skip_resume(self):
        if not self.selected_id:
            messagebox.showwarning("No Selection", "Select a session first.")
            return
        self.win.withdraw()
        try:
            self._run_opencode(["opencode", "-sk", "-s", self.selected_id])
        except RuntimeError as exc:
            messagebox.showerror("Error", str(exc))
        finally:
            self.win.deiconify()
            self.refresh()

    def export_session(self):
        if not self.selected_id:
            messagebox.showwarning("No Selection", "Select a session first.")
            return
        fname = f"session_{self.selected_id[:12]}.json"
        try:
            result = self._run_opencode(
                ["opencode", "export", self.selected_id, "--output", fname],
                capture_output=True,
            )
        except RuntimeError as exc:
            messagebox.showerror("Error", str(exc))
            return
        if result.returncode == 0:
            abspath = os.path.abspath(fname)
            messagebox.showinfo("Exported", f"Exported to {abspath}")
        else:
            messagebox.showerror("Error", result.stderr or "Export failed.")

    def delete_session(self):
        if not self.selected_id:
            messagebox.showwarning("No Selection", "Select a session first.")
            return
        title = self.detail_labels["Title:"].cget("text")
        if not messagebox.askyesno("Confirm Delete",
                                    f"Delete session '{title}'?\n"
                                    "This cannot be undone."):
            return
        try:
            result = self._run_opencode(
                ["opencode", "session", "delete", self.selected_id],
                capture_output=True,
            )
        except RuntimeError as exc:
            messagebox.showerror("Error", str(exc))
            return
        if result.returncode != 0:
            messagebox.showerror("Error", result.stderr or "Delete failed.")
        self.refresh()

    def copy_command(self):
        if not self.selected_id:
            messagebox.showwarning("No Selection", "Select a session first.")
            return
        cmd_skip = f"opencode -sk -s {self.selected_id}"
        cmd_continue = f"opencode -s {self.selected_id}"
        self.win.clipboard_clear()
        self.win.clipboard_append(cmd_skip + "\n" + cmd_continue)
        messagebox.showinfo("Command Copied",
                              f"Session command copied to clipboard:\n\n"
                              f"{cmd_skip}\n{cmd_continue}")

    def _on_close(self):
        if self.settings:
            self.settings.set("window_geometry", self.win.geometry())
        self.win.destroy()

    def run(self):
        self.win.mainloop()
