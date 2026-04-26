from collections import Counter

import numpy as np

from PokerRL.game.mahjong_two_by_one.card import MahjongCard as Card


TILE_VALUES = tuple(Card.info)
ACTION_ORDER = TILE_VALUES + ("draw", "pong", "gong", "stand", "hu", "zimo")

card_encoding_dict = {action: idx for idx, action in enumerate(ACTION_ORDER)}
card_decoding_dict = {idx: action for action, idx in card_encoding_dict.items()}


class AutoCleanCounter(Counter):
    def __setitem__(self, key, value):
        if value == 0:
            if key in self:
                del self[key]
        else:
            super(AutoCleanCounter, self).__setitem__(key, value)


def init_deck():
    deck = []
    for trait in TILE_VALUES:
        deck.append(trait)
    return deck * 4


def pile2list(pile):
    cards_list = []
    for meld in pile:
        cards_list.extend(meld)
    return cards_list


def encode_cards(cards, dtype=np.float32):
    """Encode a tile multiset as a 9x4 occupancy plane."""
    plane = np.zeros((9, 4), dtype=dtype)
    for card in set(cards):
        if card not in TILE_VALUES:
            raise ValueError("Unknown mahjong tile: {}".format(card))
        index = card_encoding_dict[card]
        count = cards.count(card)
        plane[index][:count] = 1
    return plane


def action_to_id(action):
    if action not in card_encoding_dict:
        raise ValueError("Unknown mahjong action: {}".format(action))
    return card_encoding_dict[action]


def action_from_id(action_id):
    if action_id not in card_decoding_dict:
        raise ValueError("Unknown mahjong action id: {}".format(action_id))
    return card_decoding_dict[action_id]
