# -*- coding: utf-8 -*-
from PokerRL.game.mahjong_two_by_one.card import MahjongCard as Card
from PokerRL.game.mahjong_two_by_one.judger import MahjongJudger
from PokerRL.game.mahjong_two_by_one.player import PlayState


class MahjongTrainingJudger(MahjongJudger):
    """Alternative training payoff variant from the source RLCard package."""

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

            player_id = game.round.current_player
            players_val[player_id] = fan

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
        for _tile, count in player.hand_tile_counter.items():
            if count < 2:
                return 0
        return 4

    @staticmethod
    def get_mengqing_fan(game):
        player = game.players[game.round.current_player]
        for _tile, mode in player.gong_mode.items():
            if mode != 0:
                return 0
        for meld in player.pile:
            if len(meld) == 3:
                return 0
        return 2

    @staticmethod
    def get_zhongzhang_fan(game):
        player = game.players[game.round.current_player]
        for tile in player.hand:
            if tile == 1 or tile == 9:
                return 0
        for meld in player.pile:
            if meld[0] == 1 or meld[0] == 9:
                return 0
        return 2

    @staticmethod
    def get_addiction_fan(game):
        player_id = game.round.current_player
        player = game.players[player_id]
        fan = 0

        for meld in player.pile:
            if len(meld) == 3 and player.hand_tile_counter[meld[0]] == 1:
                fan += 2
            if len(meld) == 4:
                fan += 2

        if player.player_state & PlayState.ZIMO:
            fan += 2
        if player.player_state & PlayState.HU:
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
                    fan += 2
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
                                fan += 2
                                break
                        else:
                            idx += 1

        return fan
