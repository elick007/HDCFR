from PokerRL.game.mahjong_two_by_one.utils import init_deck


class MahjongDealer:
    def __init__(self, np_random):
        self.np_random = np_random
        self.deck = init_deck()
        self.shuffle()
        self.table = []

    def shuffle(self):
        self.np_random.shuffle(self.deck)

    def deal_cards(self, player, num):
        for _ in range(num):
            card = self.deck.pop()
            player.hand.append(card)
            player.hand_tile_counter[card] += 1
