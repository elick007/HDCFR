from PokerRL.game.mahjong_two_by_one.judger import MahjongJudger


class MahjongRound:
    def __init__(self, num_players, np_random):
        self.np_random = np_random
        self.target = None
        self.current_player = 0
        self.last_player = None
        self.num_players = num_players
        self.direction = 1
        self.played_cards = []
        self.is_over = False
        self.player_before_act = 0
        self.prev_status = None
        self.valid_act = False
        self.last_cards = []
        self.is_drawed_card = True
        self.gong_mode = -1
        self.is_qianggong = False

    def proceed_round(self, game, players, action):
        if action == "draw":
            players[self.current_player].draw_card(game.dealer)
            self.is_drawed_card = True
        elif action == "zimo":
            self.is_over = True
            players[self.current_player].zimo(game.dealer)
        elif action == "hu":
            qianggong_tile = None
            if self.is_qianggong:
                opponent = players[(self.current_player + 1) % len(players)]
                gong_pile = opponent.pile.pop()
                qianggong_tile = gong_pile[0]
                del opponent.gong_mode[qianggong_tile]
            players[self.current_player].hu(game.dealer, qianggong_tile)
            self.is_over = True
        elif action == "gong":
            players[self.current_player].gong(game.dealer, self.gong_mode)
            if self.gong_mode == 2:
                tile = players[self.current_player].pile[-1][0]
                valid_act, _player, _cards = MahjongJudger.judge_hu(
                    game.dealer,
                    players[(self.current_player + 1) % len(players)],
                    tile,
                )
                if valid_act:
                    self.current_player = (self.current_player + 1) % len(players)
                    self.is_drawed_card = False
                    self.is_qianggong = True
                    return
            players[self.current_player].draw_card(game.dealer)
            self.is_drawed_card = True
        elif action == "pong":
            self.last_player = self.current_player
            players[self.current_player].pong(game.dealer)
            self.is_drawed_card = True
        else:
            players[self.current_player].play_card(game.dealer, action)
            self.last_player = self.current_player
            self.current_player = (self.current_player + 1) % len(players)
            self.is_drawed_card = False

        self.is_qianggong = False

    def get_state(self, game, players, player_id):
        if self.is_over:
            return self._state_dict(game, players, player_id, [])

        if self.is_qianggong:
            return self._state_dict(game, players, player_id, ["hu"])

        act_list = []
        if self.is_drawed_card:
            valid_act, _player, _cards = MahjongJudger.judge_zimo(game.dealer, players[player_id])
            if valid_act:
                act_list.append(valid_act)

            if len(game.dealer.deck) != 0:
                valid_act, _player, _cards = MahjongJudger.judge_gong(game.dealer, players[player_id], 0)
                if valid_act:
                    act_list.append(valid_act)
                    self.gong_mode = 0

                if self.current_player != self.last_player:
                    valid_act, _player, _cards = MahjongJudger.judge_gong(game.dealer, players[player_id], 2)
                    if valid_act:
                        act_list.append(valid_act)
                        self.gong_mode = 2

            act_list.extend(players[player_id].hand)
            return self._state_dict(game, players, player_id, act_list)

        valid_act, _player, _cards = MahjongJudger.judge_hu(game.dealer, players[player_id], game.dealer.table[-1])
        if valid_act:
            act_list.append(valid_act)

        if len(game.dealer.deck) != 0:
            valid_act, _player, _cards = MahjongJudger.judge_gong(game.dealer, players[player_id], 1)
            if valid_act:
                act_list.append(valid_act)
                self.gong_mode = 1

            valid_act, _player, _cards = MahjongJudger.judge_pong(game.dealer, players[player_id])
            if valid_act:
                act_list.append(valid_act)

            if len(act_list) == 0:
                players[self.current_player].draw_card(game.dealer)
                self.is_drawed_card = True
                return self.get_state(game, players, player_id)

            act_list.append("draw")
        else:
            if not valid_act:
                self.is_over = True

        return self._state_dict(game, players, player_id, act_list)

    def _state_dict(self, game, players, player_id, valid_actions):
        return {
            "valid_act": valid_actions,
            "table": game.dealer.table,
            "deck": game.dealer.deck,
            "player": self.current_player,
            "current_hand": players[player_id].hand,
            "players_pile": {player.player_id: player.pile for player in players},
            "action_cards": players[player_id].hand,
            "hand_tile_counter": players[player_id].hand_tile_counter,
        }
