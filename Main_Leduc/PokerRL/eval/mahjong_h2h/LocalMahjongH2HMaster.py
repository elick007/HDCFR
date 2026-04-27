import copy

import numpy as np
from tqdm import tqdm

from PokerRL.eval._.EvaluatorMasterBase import EvaluatorMasterBase
from PokerRL.rl import rl_util


class LocalMahjongH2HMaster(EvaluatorMasterBase):
    """Evaluates a MahjongTwoByOne EvalAgent against a random-action baseline."""

    def __init__(self, t_prof, chief_handle, eval_agent_cls):
        super().__init__(
            t_prof=t_prof,
            eval_env_bldr=rl_util.get_env_builder(t_prof=t_prof),
            chief_handle=chief_handle,
            evaluator_name="Mahjong_H2H_vs_Random",
            log_conf_interval=True,
        )
        self._args = t_prof.module_args["h2h"]
        self._env_bldr = rl_util.get_env_builder(t_prof=t_prof)

        if not getattr(self._env_bldr.env_cls, "IS_MAHJONG_TWO_BY_ONE", False):
            raise ValueError("LocalMahjongH2HMaster only supports MahjongTwoByOne.")

        self._eval_agent = eval_agent_cls(t_prof=t_prof)
        self._graph_name = "Evaluation/Mahjong_H2H_AvgPayoff_vs_Random"

    def update_weights(self):
        weights = self.pull_current_strat_from_chief()
        self._eval_agent.update_weights(copy.deepcopy(weights))

    def evaluate(self, iter_nr):
        for mode in self._t_prof.eval_modes_of_algo:
            self._eval_agent.set_mode(mode)
            if not self._eval_agent.can_compute_mode():
                continue

            scores_all_stacks = []
            conf_all_stacks = []

            for stack_size_idx, stack_size in enumerate(self._t_prof.eval_stack_sizes):
                self._eval_agent.set_stack_size(stack_size=stack_size)
                scores = self._run_eval(stack_size=stack_size)
                mean, conf95 = self._get_95confidence(scores=scores)
                self._log_mahjong_results(
                    agent_mode=mode,
                    stack_size_idx=stack_size_idx,
                    iter_nr=iter_nr,
                    score=mean,
                    lower_conf95=mean - conf95,
                    upper_conf95=mean + conf95,
                )
                scores_all_stacks.append(mean)
                conf_all_stacks.append(conf95)

            if self._is_multi_stack:
                mean = float(np.mean(scores_all_stacks))
                conf95 = float(np.mean(conf_all_stacks))
                self._log_mahjong_multi_stack(
                    agent_mode=mode,
                    iter_nr=iter_nr,
                    score_total=mean,
                    lower_conf95=mean - conf95,
                    upper_conf95=mean + conf95,
                )

    def _run_eval(self, stack_size):
        scores = np.empty(shape=int(self._args.n_hands * self._env_bldr.N_SEATS), dtype=np.float32)
        eval_env = self._eval_env_bldr.get_new_env(is_evaluating=True, stack_size=stack_size)

        for agent_seat in range(self._env_bldr.N_SEATS):
            for hand_idx in tqdm(range(self._args.n_hands)):
                _obs, rewards, done, _info = eval_env.reset()
                self._sync_agent_to_env(eval_env)

                while not done:
                    p_id_acting = eval_env.current_player.seat_id

                    if p_id_acting == agent_seat:
                        action_int, _ = self._eval_agent.get_action(step_env=True, need_probs=False)
                    else:
                        legal_actions = eval_env.get_legal_actions()
                        action_int = legal_actions[np.random.randint(len(legal_actions))]
                        self._eval_agent.notify_of_action(p_id_acted=p_id_acting, action_he_did=action_int)

                    _obs, rewards, done, _info = eval_env.step(action_int)

                scores[hand_idx + (agent_seat * self._args.n_hands)] = (
                    rewards[agent_seat]
                    * getattr(eval_env, "REWARD_SCALAR", 1.0)
                    * eval_env.EV_NORMALIZER
                )

        return scores

    def _sync_agent_to_env(self, env):
        self._eval_agent.load_env_state_dict({"base": {"env": env.state_dict()}})

    def _log_mahjong_results(self, agent_mode, stack_size_idx, iter_nr, score, upper_conf95, lower_conf95):
        self._ray.remote(
            self._chief_handle.add_scalar,
            self._exp_name_total[agent_mode][stack_size_idx],
            self._graph_name,
            iter_nr,
            score,
        )
        self._ray.remote(
            self._chief_handle.add_scalar,
            self._exp_names_conf[agent_mode][stack_size_idx][0],
            self._graph_name + "_low_conf",
            iter_nr,
            lower_conf95,
        )
        self._ray.remote(
            self._chief_handle.add_scalar,
            self._exp_names_conf[agent_mode][stack_size_idx][1],
            self._graph_name + "_high_conf",
            iter_nr,
            upper_conf95,
        )

    def _log_mahjong_multi_stack(self, agent_mode, iter_nr, score_total, upper_conf95, lower_conf95):
        self._ray.remote(
            self._chief_handle.add_scalar,
            self._exp_name_multi_stack[agent_mode],
            self._graph_name,
            iter_nr,
            score_total,
        )
        self._ray.remote(
            self._chief_handle.add_scalar,
            self._exp_names_multi_stack_conf[agent_mode][0],
            self._graph_name + "_low_conf",
            iter_nr,
            lower_conf95,
        )
        self._ray.remote(
            self._chief_handle.add_scalar,
            self._exp_names_multi_stack_conf[agent_mode][1],
            self._graph_name + "_high_conf",
            iter_nr,
            upper_conf95,
        )
