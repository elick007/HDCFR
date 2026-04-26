# -*- coding: utf-8 -*-
import math

from PokerRL.game.mahjong_two_by_one.card import MahjongCard as Card
from PokerRL.game.mahjong_two_by_one.player import PlayState


class MahjongJudger:
    def __init__(self, np_random):
        self.np_random = np_random

    @staticmethod
    def judge_zimo(dealer, player):
        zimo, player, card = MahjongJudger.judge_hu(dealer, player)
        if zimo:
            return "zimo", player, card
        return False, None, None

    @staticmethod
    def judge_pong(dealer, player):
        last_card = dealer.table[-1]
        for card, count in player.hand_tile_counter.items():
            if count >= 2 and card == last_card:
                return "pong", player, last_card
        return False, None, None

    @staticmethod
    def judge_gong(dealer, player, mode):
        if mode == 0:
            for card, count in player.hand_tile_counter.items():
                if count == 4:
                    return "gong", player, card
        elif mode == 1:
            last_card = dealer.table[-1]
            for card, count in player.hand_tile_counter.items():
                if card == last_card and count == 3:
                    return "gong", player, last_card
        elif mode == 2:
            for meld in player.pile:
                if len(meld) == 3 and player.hand_tile_counter[meld[0]] == 1:
                    return "gong", player, meld[0]
        return False, None, None

    def judge_game(self, game):
        players_val = [0, 0]
        win_player = -1

        if game.round.is_over:
            player = game.players[game.round.current_player]
            if not (player.player_state & PlayState.ZIMO) and not (player.player_state & PlayState.HU):
                for idx, player_i in enumerate(game.players):
                    for tile in Card.info:
                        if MahjongJudger.judge_hu(game.dealer, player_i, tile)[0]:
                            players_val[idx] = 2
                            break
                if players_val[0] != players_val[1]:
                    win_player = 0 if players_val[0] > players_val[1] else 1
                return True, win_player, players_val

            fan = 0
            fan += self.get_duiduihu_fan(game)
            fan += self.get_mengqing_fan(game)
            fan += self.get_zhongzhang_fan(game)
            fan += self.get_addiction_fan(game)
            fan = min(fan, 4)

            player_id = game.round.current_player
            players_val[player_id] = math.ldexp(1, fan)

            for idx in range(game.num_players):
                for meld_idx, meld in enumerate(game.players[idx].pile):
                    if len(meld) == 4:
                        mode = game.players[idx].gong_mode[meld[0]]
                        players_val[idx] += 1 if mode == 2 else 2
                        if (player.player_state & PlayState.HU) and idx != game.round.current_player:
                            opponent = game.players[idx]
                            if (opponent.player_state & PlayState.GONG) and meld_idx == len(opponent.pile) - 1:
                                players_val[idx] -= 1 if mode == 2 else 2
            return True, player_id, players_val

        return False, win_player, players_val

    @staticmethod
    def get_duiduihu_fan(game):
        player = game.players[game.round.current_player]
        for tile, count in player.hand_tile_counter.items():
            if count < 2:
                return 0
        return 2

    @staticmethod
    def get_mengqing_fan(game):
        player = game.players[game.round.current_player]
        for _tile, mode in player.gong_mode.items():
            if mode != 0:
                return 0
        for meld in player.pile:
            if len(meld) == 3:
                return 0
        return 1

    @staticmethod
    def get_zhongzhang_fan(game):
        player = game.players[game.round.current_player]
        for tile in player.hand:
            if tile == 1 or tile == 9:
                return 0
        for meld in player.pile:
            if meld[0] == 1 or meld[0] == 9:
                return 0
        return 1

    @staticmethod
    def count_physical_tiles(player, tile):
        count = player.hand_tile_counter[tile]
        for meld in player.pile:
            if meld[0] == tile:
                count += len(meld)
        return count

    @staticmethod
    def get_root_fan(player):
        fan = 0
        for tile in Card.info:
            if MahjongJudger.count_physical_tiles(player, tile) == 4:
                fan += 1
        return fan

    @staticmethod
    def is_jin_gou_hu(player):
        return len(player.pile) == 4 and len(player.hand) == 2

    @staticmethod
    def get_addiction_fan(game):
        player_id = game.round.current_player
        player = game.players[player_id]
        fan = 0

        fan += MahjongJudger.get_root_fan(player)

        if (player.player_state & PlayState.ZIMO) and (player.player_state & PlayState.GONG_DRAW):
            fan += 1

        if player.player_state & PlayState.HU:
            opponent = game.players[(player_id + 1) % 2]
            if opponent.player_state & PlayState.GONG:
                fan += 1

        if (player.player_state & PlayState.ZIMO) and len(game.dealer.deck) == 0:
            fan += 1

        if MahjongJudger.is_jin_gou_hu(player):
            fan += 1

        if (player.player_state & PlayState.HU) and len(game.dealer.deck) == 0:
            fan += 1

        if player.player_state & PlayState.FIRST_ROUND:
            fan += 3 if player_id == 0 else 2

        if player.player_state & PlayState.ZIMO:
            fan += 1

        if player.hand and player.hand[-1] == 5 and len(player.hand) > 3:
            hand = player.hand.copy()
            can_score = True
            try:
                hand.remove(4)
                hand.remove(5)
                hand.remove(6)
            except ValueError:
                can_score = False

            if can_score:
                if len(hand) == 0:
                    fan += 1
                else:
                    hand = sorted(hand)
                    idx = 0
                    for i in range(len(hand)):
                        if i != idx:
                            continue
                        tmp_hand = hand.copy()
                        same_count = tmp_hand.count(hand[i])
                        if same_count >= 2:
                            del tmp_hand[i:i + 2]
                            idx += same_count
                            if MahjongJudger.judge_all_three(tmp_hand):
                                fan += 1
                                break
                        else:
                            idx += 1

        return fan

    @staticmethod
    def judge_all_three(cards):
        if len(cards) == 0:
            return True
        first_count = cards.count(cards[0])
        if first_count == 3:
            del cards[:3]
            return MahjongJudger.judge_all_three(cards)
        if cards[0] + 1 in cards and cards[0] + 2 in cards:
            cards.remove(cards[0] + 2)
            cards.remove(cards[0] + 1)
            cards.remove(cards[0])
            return MahjongJudger.judge_all_three(cards)
        return False

    @staticmethod
    def judge_hu(dealer, player, table_card=None):
        hand = player.hand.copy()
        if table_card is not None:
            hand.append(table_card)
        hand = sorted(hand)

        idx = 0
        for i in range(len(hand)):
            if i != idx:
                continue
            tmp_hand = hand.copy()
            same_count = tmp_hand.count(hand[i])
            if same_count >= 2:
                del tmp_hand[i:i + 2]
                idx += same_count
                if MahjongJudger.judge_all_three(tmp_hand):
                    return "hu", player, table_card if table_card is not None else player.hand[-1]
            else:
                idx += 1
        return False, None, None
