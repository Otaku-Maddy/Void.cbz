
class PageNavigator:

    def __init__(
        self,
        total_pages,
        current_page=0,
        mode="single",
        direction="rtl",
        separate_cover=True
    ):

        self.total_pages = max(0, total_pages)

        self.current_page = max(
            0,
            min(current_page, self.total_pages - 1)
        )

        self.landscape_pages = set()
        self.auto_landscape = True
        self.mode = mode
        self.direction = direction
        self.separate_cover = separate_cover

    def spreads(self):

        if self.mode != "double":

            return [
                [i]
                for i in range(self.total_pages)
            ]

        result = []

        start = 0

        if self.separate_cover and self.total_pages:

            result.append([0])
            start = 1

        i = start
        while i < self.total_pages:
            pages = [i]
            if (i + 1 < self.total_pages and not (
                self.auto_landscape and (
                    i in self.landscape_pages or i + 1 in self.landscape_pages
                )
            )):
                pages.append(i + 1)
            result.append(pages)
            i += len(pages)

        return result

    def spread_index(self):

        for index, pages in enumerate(self.spreads()):

            if self.current_page in pages:
                return index

        return 0

    def visible_pages(self):

        spreads = self.spreads()

        if not spreads:
            return []

        pages = spreads[self.spread_index()].copy()

        if self.direction == "rtl":
            pages.reverse()

        return pages

    def next_page(self):

        spreads = self.spreads()

        if not spreads:
            return

        index = min(
            self.spread_index() + 1,
            len(spreads) - 1
        )

        self.current_page = spreads[index][0]

    def previous_page(self):

        spreads = self.spreads()

        if not spreads:
            return

        index = max(
            0,
            self.spread_index() - 1
        )

        self.current_page = spreads[index][0]

    def jump_to(self, page):

        self.current_page = max(
            0,
            min(page, self.total_pages - 1)
        )

    def can_next(self):

        return (
            self.spread_index()
            < len(self.spreads()) - 1
        )

    def can_previous(self):

        return self.spread_index() > 0

    def counter(self):

        pages = sorted(self.visible_pages())

        if not pages:
            return "0 / 0"

        if len(pages) == 1:

            return (
                f"{pages[0] + 1} / "
                f"{self.total_pages}"
            )

        return (
            f"{pages[0] + 1}–{pages[-1] + 1}"
            f" / {self.total_pages}"
        )
