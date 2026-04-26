from enum import IntFlag, auto

from PokerRL.game.mahjong_two_by_one.utils import AutoCleanCounter


class PlayState(IntFlag):
    FIRST_ROUND = auto()
    ZIMO = auto()
    HU = auto()
    GONG = auto()
    GONG_DRAW = auto()


class MahjongPlayer:
    def __init__(self, player_id, np_random):
        self.np_random = np_random
        self.player_id = player_id
        self.hand = []
        self.pile = []
        self.pass_cards = set()
        self.hand_tile_counter = AutoCleanCounter(self.hand)
        self.gong_mode = {}
        self.player_state = PlayState.FIRST_ROUND

    def get_player_id(self):
        return self.player_id

    def draw_card(self, dealer):
        card = dealer.deck.pop()
        self.hand.append(card)
        self.hand_tile_counter[card] += 1
        if self.player_state & PlayState.GONG:
            if self.player_state & PlayState.GONG_DRAW:
                self.player_state &= ~PlayState.GONG
                self.player_state &= ~PlayState.GONG_DRAW
            else:
                self.player_state |= PlayState.GONG_DRAW
        return card

    def play_card(self, dealer, card_id):
        self.hand.remove(card_id)
        self.hand_tile_counter[card_id] -= 1
        dealer.table.append(card_id)
        self.player_state &= ~PlayState.FIRST_ROUND
        self.player_state &= ~PlayState.GONG_DRAW

    def zimo(self, dealer):
        self.player_state |= PlayState.ZIMO

    def hu(self, dealer, qianghu_tile=None):
        if qianghu_tile is not None:
            last_card = qianghu_tile
        else:
            last_card = dealer.table.pop(-1)
        self.hand.append(last_card)
        self.hand_tile_counter[last_card] += 1
        self.player_state |= PlayState.HU

    def gong(self, dealer, mode):
        self.player_state |= PlayState.GONG
        if mode == 0:
            return self._an_gong()
        if mode == 1:
            return self._ming_gong(dealer)
        if mode == 2:
            return self._jia_gong()
        raise ValueError("Unknown gong mode: {}".format(mode))

    def _an_gong(self):
        for card_id, count in self.hand_tile_counter.items():
            if count == 4:
                self._remove_from_hand(card_id, 4)
                self.pile.append([card_id] * 4)
                self.gong_mode[card_id] = 0
                return card_id
        raise ValueError("No legal an-gong in hand")

    def _ming_gong(self, dealer):
        card_id = dealer.table[-1]
        self._remove_from_hand(card_id, 3)
        last_card = dealer.table.pop(-1)
        if last_card != card_id:
            raise ValueError("Last table tile does not match ming-gong tile")
        self.pile.append([last_card] * 4)
        self.gong_mode[card_id] = 1
        return card_id

    def _jia_gong(self):
        for idx, meld in enumerate(self.pile):
            card_id = meld[0]
            if len(meld) == 3 and self.hand_tile_counter[card_id] == 1:
                self._remove_from_hand(card_id, 1)
                del self.pile[idx]
                self.pile.append([card_id] * 4)
                self.gong_mode[card_id] = 2
                return card_id
        raise ValueError("No legal jia-gong in hand")

    def pong(self, dealer):
        card_id = dealer.table[-1]
        self._remove_from_hand(card_id, 2)
        last_card = dealer.table.pop(-1)
        self.pile.append([last_card] * 3)
        return card_id

    def make_pass(self, dealer):
        self.pass_cards.add(dealer.table[-1])

    def _remove_from_hand(self, card_id, count):
        for _ in range(count):
            self.hand.remove(card_id)
            self.hand_tile_counter[card_id] -= 1
