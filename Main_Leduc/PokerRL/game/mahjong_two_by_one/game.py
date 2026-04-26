from copy import deepcopy

import numpy as np

from PokerRL.game.mahjong_two_by_one.dealer import MahjongDealer as Dealer
from PokerRL.game.mahjong_two_by_one.judger import MahjongJudger as Judger
from PokerRL.game.mahjong_two_by_one.player import MahjongPlayer as Player
from PokerRL.game.mahjong_two_by_one.round import MahjongRound as Round


class MahjongGame:
    def __init__(self, allow_step_back=False, seed=None):
        self.allow_step_back = allow_step_back
        self.np_random = np.random.RandomState(seed)
        self.num_players = 2
        self.winner = -1

    def seed(self, seed=None):
        self.np_random = np.random.RandomState(seed)
        return seed

    def init_game(self):
        self.dealer = Dealer(self.np_random)
        self.players = [Player(i, self.np_random) for i in range(self.num_players)]
        self.judger = Judger(self.np_random)
        self.round = Round(self.num_players, self.np_random)

        for player in self.players:
            self.dealer.deal_cards(player, 7)

        self.history = []
        self.dealer.deal_cards(self.players[self.round.current_player], 1)

        state = self.get_state(self.round.current_player)
        self.cur_state = state
        return state, self.round.current_player

    def step(self, action):
        if self.allow_step_back:
            hist_dealer = deepcopy(self.dealer)
            hist_round = deepcopy(self.round)
            hist_players = deepcopy(self.players)
            self.history.append((hist_dealer, hist_players, hist_round))

        self.round.proceed_round(self, self.players, action)
        state = self.get_state(self.round.current_player)
        self.cur_state = state
        return state, self.round.current_player

    def step_back(self):
        if not self.history:
            return False
        self.dealer, self.players, self.round = self.history.pop()
        self.cur_state = self.get_state(self.round.current_player)
        return True

    def get_state(self, player_id):
        return self.round.get_state(self, self.players, player_id)

    @staticmethod
    def get_legal_actions(state):
        return state["valid_act"]

    @staticmethod
    def get_num_actions():
        return 15

    def get_num_players(self):
        return self.num_players

    def get_player_id(self):
        return self.round.current_player

    def is_over(self):
        win, player, _values = self.judger.judge_game(self)
        self.winner = player
        return win

    def get_payoffs(self):
        is_over, player, payoffs = self.judger.judge_game(self)
        if not is_over:
            return np.zeros(self.num_players, dtype=np.float32)

        delta = abs(payoffs[0] - payoffs[1])
        final_payoffs = np.zeros(self.num_players, dtype=np.float32)
        if player >= 0 and delta != 0:
            final_payoffs[player] = delta
            final_payoffs[(player + 1) % 2] = -delta
        return final_payoffs
