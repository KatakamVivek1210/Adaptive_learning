# problems_storage.py - simple JSON-backed data access layer
# For the challenge we use an on-disk JSON file as the "problem database".
# This module exposes CRUD-like methods and keeps an in-memory list for speed.

import json, os
from threading import Lock

DATA_FILE = os.path.join(os.path.dirname(__file__), 'problems', 'ProblemSet.json')

class ProblemsStorage:
    def __init__(self):
        self.lock = Lock()
        self._load()

    def _load(self):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                self.problems = json.load(f)
        except Exception:
            self.problems = []

    def _save(self):
        with self.lock:
            with open(DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.problems, f, indent=2)

    def get_all(self):
        return self.problems.copy()

    def get(self, pid):
        for p in self.problems:
            if p.get('id') == pid:
                return p
        return None

    def create(self, problem):
        self.problems.append(problem)
        self._save()

    def delete(self, pid):
        for i,p in enumerate(self.problems):
            if p.get('id') == pid:
                self.problems.pop(i)
                self._save()
                return True
        return False

    def update(self, pid, data):
        for i,p in enumerate(self.problems):
            if p.get('id') == pid:
                self.problems[i] = data
                self._save()
                return True
        return False