class MahjongCard:
    """Tile metadata for two-player one-suit mahjong."""

    info = [1, 2, 3, 4, 5, 6, 7, 8, 9]

    def __init__(self, trait):
        self.trait = trait
        self.index_num = 0

    def get_str(self):
        return self.trait

    def set_index_num(self, index_num):
        self.index_num = index_num

    def __str__(self):
        return str(self.trait)
