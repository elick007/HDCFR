import copy

import numpy as np


class MahjongTwoByOneWrapper:
    def __init__(self, env, env_bldr_that_built_me):
        self.env = env
        self.env_bldr = env_bldr_that_built_me
        self._list_of_obs_this_episode = []

    def reset(self, deck_state_dict=None):
        obs, rewards, done, info = self.env.reset()
        self._list_of_obs_this_episode = [obs]
        return obs, rewards, done, info

    def step(self, action):
        obs, rewards, done, info = self.env.step(action)
        self._list_of_obs_this_episode.append(obs)
        return obs, rewards, done, info

    def step_from_processed_tuple(self, action):
        return self.step(action[0] if isinstance(action, (tuple, list)) else action)

    def step_raise_pot_frac(self, pot_frac):
        raise NotImplementedError("Mahjong does not support poker raise fractions.")

    def get_current_obs(self, env_obs=None):
        if env_obs is not None:
            return env_obs
        return self.env.get_current_obs()

    def state_dict(self):
        return {"base": {"env": self.env.state_dict()}}

    def load_state_dict(self, state_dict):
        self.env.load_state_dict(state_dict["base"]["env"])

    def print_obs(self, wrapped_obs=None):
        self.env.print_obs(self.get_current_obs() if wrapped_obs is None else wrapped_obs)

    def set_to_public_tree_node_state(self, node):
        raise NotImplementedError("Public-tree evaluation is not implemented for mahjong_two_by_one.")


class MahjongTwoByOneRules:
    RANGE_SIZE = 1
    N_HOLE_CARDS = 0
    N_RANKS = 9
    N_SUITS = 1
    N_CARDS_IN_DECK = 36
    SUITS_MATTER = False
    ALL_ROUNDS_LIST = [0]


class MahjongTwoByOneEnvBuilder:
    WRAPPER_CLS = MahjongTwoByOneWrapper

    def __init__(self, env_cls, env_args):
        self.env_cls = env_cls
        self.env_args = env_args
        self.rules = MahjongTwoByOneRules
        self.lut_holder = None

        self.N_SEATS = env_args.n_seats
        self.N_ACTIONS = env_args.N_ACTIONS
        self.pub_obs_size = env_cls.FLAT_OBS_SIZE
        self.priv_obs_size = 0
        self.complete_obs_size = self.pub_obs_size

        self.obs_board_idxs = []
        self.obs_players_idxs = [[] for _ in range(self.N_SEATS)]
        self.obs_table_state_idxs = list(range(self.pub_obs_size))
        self.obs_size_board = 0
        self.obs_size_player_info_each = 0
        self.obs_size_table_state = self.pub_obs_size

    def get_new_env(self, is_evaluating, stack_size=None):
        args = copy.deepcopy(self.env_args)
        if stack_size is not None:
            args.starting_stack_sizes_list = copy.deepcopy(stack_size)
        return self.env_cls(env_args=args, is_evaluating=is_evaluating)

    def get_new_wrapper(self, is_evaluating, init_from_env=None, stack_size=None):
        env = init_from_env if init_from_env is not None else self.get_new_env(
            is_evaluating=is_evaluating,
            stack_size=stack_size,
        )
        return self.WRAPPER_CLS(env=env, env_bldr_that_built_me=self)

    def get_range_size(self):
        return self.rules.RANGE_SIZE
