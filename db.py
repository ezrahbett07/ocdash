import os
import sqlite3

DB_PATH = os.path.expanduser("~/.local/share/opencode/opencode.db")

VALID_SORT_FIELDS = {"time_updated", "time_created"}


class SessionDB:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path

    def get_sessions(self, search="", sort_field="time_updated",
                     sort_desc=True, project=None, show_subagents=False):
        if sort_field not in VALID_SORT_FIELDS:
            sort_field = "time_updated"
        direction = "DESC" if sort_desc else "ASC"

        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        q = """SELECT id, title, time_created, time_updated, cost,
                       tokens_input, tokens_output, agent, directory
                FROM session
               WHERE title IS NOT NULL"""
        params = []
        if search:
            q += " AND title LIKE ?"
            params.append(f"%{search}%")
        if project:
            q += " AND directory = ?"
            params.append(project)
        if not show_subagents:
            q += " AND parent_id IS NULL"
        q += f" ORDER BY {sort_field} {direction}"
        cur.execute(q, params)
        rows = cur.fetchall()
        conn.close()
        return rows

    def get_projects(self):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("""SELECT DISTINCT directory FROM session
                       WHERE directory IS NOT NULL AND parent_id IS NULL
                       ORDER BY directory""")
        projects = [row[0] for row in cur.fetchall()]
        conn.close()
        return projects
