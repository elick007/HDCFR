import datetime

from DREAM_and_DeepCFR.EvalAgentDeepCFR import EvalAgentDeepCFR
from DREAM_and_DeepCFR.TrainingProfile import TrainingProfile
from DREAM_and_DeepCFR.workers.driver.Driver import Driver
from PokerRL.eval.head_to_head.H2HArgs import H2HArgs
from PokerRL.game.games import MahjongTwoByOne


MAHJONG_TWO_BY_ONE_DREAM_HYPERS = {
    "name": "MahjongTwoByOne_DREAM",
    "checkpoint_freq": 100,
    "eval_agent_export_freq": 50,
    "n_iterations": 800,

    "n_learner_actor_workers": 1,
    "nn_type": "feedforward",
    "sampler": "learned_baseline",
    "os_eps": 0.35,
    "periodic_restart": 5,

    "n_traversals_per_iter": 1600,
    "n_batches_adv_training": 2500,
    "n_batches_per_iter_baseline": 800,
    "n_batches_avrg_training": 3500,
    "avrg_training_freq": 10,

    "dim_adv": 128,
    "dim_baseline": 128,
    "dim_avrg": 128,
    "lr_adv": 7e-4,
    "lr_avrg": 7e-4,

    "mini_batch_size_adv": 1024,
    "batch_size_baseline": 512,
    "mini_batch_size_avrg": 1024,
    "max_buffer_size_adv": int(8e5),
    "max_buffer_size_baseline": int(5e5),
    "max_buffer_size_avrg": int(8e5),

    "n_h2h_hands": 400,
    "eval_methods": {
        "mahjong_h2h": 25,
    },
}


def build_mahjong_two_by_one_dream(t_str=None, is_distributed=False):
    if t_str is None:
        t_str = datetime.datetime.now().strftime('%Y-%m-%d-%H-%M-%S')

    hp = MAHJONG_TWO_BY_ONE_DREAM_HYPERS.copy()
    name_str = hp["name"]
    n_learner_actor_workers = hp["n_learner_actor_workers"] if is_distributed else 1

    return Driver(
        t_prof=TrainingProfile(
            checkpoint_freq=hp["checkpoint_freq"],
            eval_agent_export_freq=hp["eval_agent_export_freq"],
            log_verbose=False,
            name=name_str,
            path_data='./saved_data/' + name_str + '_' + t_str,
            n_learner_actor_workers=n_learner_actor_workers,
            nn_type=hp["nn_type"],
            sampler=hp["sampler"],

            game_cls=MahjongTwoByOne,

            n_traversals_per_iter=hp["n_traversals_per_iter"] / n_learner_actor_workers,
            n_batches_adv_training=hp["n_batches_adv_training"],
            n_batches_per_iter_baseline=hp["n_batches_per_iter_baseline"],
            n_batches_avrg_training=hp["n_batches_avrg_training"],
            avrg_training_freq=hp["avrg_training_freq"],

            batch_size_baseline=int(hp["batch_size_baseline"] / n_learner_actor_workers),
            mini_batch_size_adv=int(hp["mini_batch_size_adv"] / n_learner_actor_workers),
            mini_batch_size_avrg=int(hp["mini_batch_size_avrg"] / n_learner_actor_workers),
            max_buffer_size_adv=int(hp["max_buffer_size_adv"] / n_learner_actor_workers),
            max_buffer_size_baseline=int(hp["max_buffer_size_baseline"] / n_learner_actor_workers),
            max_buffer_size_avrg=int(hp["max_buffer_size_avrg"] / n_learner_actor_workers),

            dim_adv=hp["dim_adv"],
            dim_baseline=hp["dim_baseline"],
            dim_avrg=hp["dim_avrg"],
            lr_adv=hp["lr_adv"],
            lr_avrg=hp["lr_avrg"],
            os_eps=hp["os_eps"],
            periodic_restart=hp["periodic_restart"],
            h2h_args=H2HArgs(n_hands=hp["n_h2h_hands"]),

            eval_modes_of_algo=(
                EvalAgentDeepCFR.EVAL_MODE_AVRG_NET,
            ),

            DISTRIBUTED=is_distributed,

            device_inference="cpu",
            device_training="cpu",
            device_parameter_server="cpu",
        ),
        eval_methods=hp["eval_methods"],
        n_iterations=hp["n_iterations"],
    )


if __name__ == '__main__':
    ctrl = build_mahjong_two_by_one_dream(is_distributed=False)
    ctrl.run()
