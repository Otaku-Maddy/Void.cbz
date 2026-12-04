from collections import OrderedDict

class PixmapCache:
    """LRU cache with approximate decoded pixel byte accounting."""
    def __init__(self, budget):
        self.budget = budget
        self.items = OrderedDict()
        self.bytes = 0

    def __contains__(self, key):
        return key in self.items

    def __getitem__(self, key):
        self.items.move_to_end(key)
        return self.items[key][0]

    def __setitem__(self, key, value):
        size = value.width() * value.height() * max(4, (value.depth()+7)//8)
        if key in self.items:
            self.bytes -= self.items.pop(key)[1]
        if size > self.budget:
            return
        while self.items and self.bytes + size > self.budget:
            self.bytes -= self.items.popitem(last=False)[1][1]
        self.items[key] = (value, size)
        self.bytes += size

    def clear(self):
        self.items.clear()
        self.bytes = 0
