"""Text insertion and cursor logic shared by the Pygame chat field and tests."""
from dataclasses import dataclass

@dataclass
class TextEditor:
    text: str = ''
    cursor: int = 0
    selected_all: bool = False
    limit: int = 900

    def reset(self, text=''):
        self.text = str(text)[:self.limit]
        self.cursor = len(self.text)
        self.selected_all = False

    def insert(self, value):
        value = str(value)
        if self.selected_all:
            self.reset()
        room = max(0, self.limit - len(self.text))
        value = value[:room]
        self.text = self.text[:self.cursor] + value + self.text[self.cursor:]
        self.cursor += len(value)

    def backspace(self):
        if self.selected_all:
            self.reset()
        elif self.cursor > 0:
            self.text = self.text[:self.cursor - 1] + self.text[self.cursor:]
            self.cursor -= 1

    def delete(self):
        if self.selected_all:
            self.reset()
        elif self.cursor < len(self.text):
            self.text = self.text[:self.cursor] + self.text[self.cursor + 1:]

    def move(self, delta):
        if self.selected_all:
            self.cursor = len(self.text) if delta > 0 else 0
            self.selected_all = False
        else:
            self.cursor = max(0, min(len(self.text), self.cursor + delta))

    def home(self):
        self.cursor = 0
        self.selected_all = False

    def end(self):
        self.cursor = len(self.text)
        self.selected_all = False

    def select_all(self):
        self.selected_all = bool(self.text)

    def cut(self):
        content = self.text if self.selected_all else ''
        if content:
            self.reset()
        return content
