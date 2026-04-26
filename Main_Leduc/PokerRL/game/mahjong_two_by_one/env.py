from collections import OrderedDict
from copy import deepcopy

import numpy as np

try:
    from gym import spaces
except ImportError:  # pragma: no cover
    spaces = None

from PokerRL.game.mahjong_two_by_one.game import MahjongGame
from PokerRL.game.mahjong_two_by_one.utils import (
    action_from_id,
    action_to_id,
    card_decoding_dict,
    card_encoding_dict,
    encode_cards,
    pile2list,
)
from PokerRL.game.PokerEnvStateDictEnums import EnvDictIdxs


class _SeatProxy:
    def __init__(self, seat_id):
        self.seat_id = seat_id


class MahjongTwoByOneEnvArgs:
    def __init__(self,
                 n_seats=2,
                 starting_stack_sizes_list=None,
                 allow_step_back=False,
                 seed=None,
                 **kwargs):
        if n_seats != 2:
            raise ValueError("mahjong_two_by_one only supports 2 players.")
        self.allow_step_back = allow_step_back
        self.seed = seed
        self.n_seats = n_seats
        self.N_ACTIONS = len(card_encoding_dict)
        self.starting_stack_sizes_list = starting_stack_sizes_list or [None for _ in range(n_seats)]
        self.supports_br_eval = False


class MahjongTwoByOneEnv:
    """PokerRL-local env wrapper for the migrated two-player one-suit mahjong game."""

    ARGS_CLS = MahjongTwoByOneEnvArgs
    DEFAULT_STACK_SIZE = 1
    EV_NORMALIZER = 1.0
    WIN_METRIC = None
    IS_MAHJONG_TWO_BY_ONE = True
    IS_FIXED_LIMIT_GAME = False
    IS_POT_LIMIT_GAME = False
    N_SEATS = 2
    N_ACTIONS = len(card_encoding_dict)
    OBS_SHAPE = (4, 9, 4)
    FLAT_OBS_SIZE = int(np.prod(OBS_SHAPE))
    RANGE_SIZE = 1

    def __init__(self, env_args=None, is_evaluating=False):
        self.env_args = env_args if env_args is not None else MahjongTwoByOneEnvArgs()
        self.IS_EVALUATING = is_evaluating
        self.game = MahjongGame(
            allow_step_back=self.env_args.allow_step_back,
            seed=self.env_args.seed,
        )
        self.action_id = card_encoding_dict
        self.de_action_id = card_decoding_dict
        self.state_shape = [list(self.OBS_SHAPE) for _ in range(self.N_SEATS)]
        self.action_shape = [None for _ in range(self.N_SEATS)]
        self.action_record = []
        self._raw_state = None
        self._player_id = 0
        self.current_player = _SeatProxy(0)

        if spaces is not None:
            self.observation_space = spaces.Box(
                low=0.0,
                high=1.0,
                shape=(self.FLAT_OBS_SIZE,),
                dtype=np.float32,
            )
            self.action_space = spaces.Discrete(self.N_ACTIONS)
        else:
            self.observation_space = None
            self.action_space = None

    def reset(self):
        self._raw_state, self._player_id = self.game.init_game()
        self.action_record = []
        self._sync_current_player()
        obs = self._extract_state(self._raw_state)["obs"].reshape(-1).astype(np.float32)
        return obs, np.zeros(self.N_SEATS, dtype=np.float32), False, self._info()

    def step(self, action):
        legal_actions = self.get_legal_actions()
        if action not in legal_actions:
            raise ValueError("Illegal action {}. Legal actions are {}".format(action, legal_actions))

        raw_action = self._decode_action(action)
        self.action_record.append((self.get_player_id(), raw_action))
        self._raw_state, self._player_id = self.game.step(raw_action)
        self._sync_current_player()

        done = self.game.is_over()
        rewards = self.game.get_payoffs() if done else np.zeros(self.N_SEATS, dtype=np.float32)
        obs = self._extract_state(self._raw_state)["obs"].reshape(-1).astype(np.float32)
        return obs, rewards, done, self._info()

    def step_back(self):
        if not self.env_args.allow_step_back:
            raise Exception("Step back is off. Set allow_step_back=True in MahjongTwoByOneEnvArgs.")
        if not self.game.step_back():
            return False
        if self.action_record:
            self.action_record.pop()
        self._player_id = self.game.get_player_id()
        self._raw_state = self.game.get_state(self._player_id)
        self._sync_current_player()
        return True

    def get_current_obs(self, is_terminal=False):
        if is_terminal or self._raw_state is None:
            return np.zeros(self.FLAT_OBS_SIZE, dtype=np.float32)
        return self._extract_state(self._raw_state)["obs"].reshape(-1).astype(np.float32)

    def get_state(self, player_id=None):
        if player_id is None:
            player_id = self.get_player_id()
        return self._extract_state(self.game.get_state(player_id))

    def get_legal_actions(self):
        return list(self._get_legal_actions(self._raw_state).keys())

    def get_legal_action_dict(self):
        return self._get_legal_actions(self._raw_state)

    def get_random_action(self):
        legal_actions = self.get_legal_actions()
        return legal_actions[self.game.np_random.randint(len(legal_actions))]

    def get_player_id(self):
        return self.game.get_player_id()

    def get_payoffs(self):
        return self.game.get_payoffs()

    def is_over(self):
        return self.game.is_over()

    def get_range_idx(self, p_id):
        return 0

    def state_dict(self):
        return {
            "game": deepcopy(self.game),
            "raw_state": deepcopy(self._raw_state),
            "player_id": self._player_id,
            "action_record": deepcopy(self.action_record),
            EnvDictIdxs.current_player: self.get_player_id(),
            EnvDictIdxs.is_evaluating: self.IS_EVALUATING,
        }

    def load_state_dict(self, state_dict, blank_private_info=False):
        self.game = deepcopy(state_dict["game"])
        self._raw_state = deepcopy(state_dict["raw_state"])
        self._player_id = state_dict["player_id"]
        self.action_record = deepcopy(state_dict["action_record"])
        self.IS_EVALUATING = state_dict.get(EnvDictIdxs.is_evaluating, self.IS_EVALUATING)
        self._sync_current_player()

    def set_stack_size(self, stack_size):
        pass

    def print_obs(self, wrapped_obs=None):
        print(self.get_current_obs() if wrapped_obs is None else wrapped_obs)

    def seed(self, seed=None):
        self.env_args.seed = seed
        return self.game.seed(seed)

    def _extract_state(self, state):
        players_pile = state["players_pile"]
        hand_rep = encode_cards(state["current_hand"])
        table_rep = encode_cards(state["table"])
        piles_rep = [encode_cards(pile2list(players_pile[p])) for p in sorted(players_pile)]
        obs = np.array([hand_rep, table_rep] + piles_rep, dtype=np.float32)

        return {
            "obs": obs,
            "legal_actions": self._get_legal_actions(state),
            "raw_obs": state,
            "raw_legal_actions": [action for action in state["valid_act"]],
            "action_record": self.action_record,
        }

    def _decode_action(self, action_id):
        return action_from_id(action_id)

    def _get_legal_actions(self, state):
        legal_action_id = OrderedDict()
        if state is None:
            return legal_action_id

        for action in self.game.get_legal_actions(state):
            legal_action_id[action_to_id(action)] = None
        return legal_action_id

    def _info(self):
        return {
            "current_player": self.get_player_id(),
            "legal_actions": self.get_legal_actions(),
            "raw_state": self._raw_state,
            "action_record": self.action_record,
            "payoffs": self.get_payoffs() if self.game.is_over() else np.zeros(self.N_SEATS, dtype=np.float32),
        }

    def _sync_current_player(self):
        self.current_player = _SeatProxy(self.game.get_player_id())


class MahjongTwoByOne(MahjongTwoByOneEnv):
    """Registered game class usable as game_cls=MahjongTwoByOne."""

    pass
