"""Printer-independent page state for photo-layout editors."""


class PageManager:
    def __init__(self):
        self.pages = [{}]
        self.current_index = 0

    @property
    def count(self):
        return len(self.pages)

    def current(self):
        return self.pages[self.current_index]

    def add_page(self):
        self.pages.append({})
        return len(self.pages) - 1

    def goto(self, index):
        if 0 <= index < self.count:
            self.current_index = index
            return True
        return False

    def next_empty(self, slots, start_index=0):
        for index in range(start_index, self.count):
            for sid in slots:
                if sid not in self.pages[index]:
                    return index, sid
        return self.add_page(), slots[0]
