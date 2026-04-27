import ray
import torch

from PokerRL.eval.mahjong_h2h.LocalMahjongH2HMaster import LocalMahjongH2HMaster


@ray.remote(num_cpus=1, num_gpus=1 if torch.cuda.is_available() else 0)
class DistMahjongH2HMaster(LocalMahjongH2HMaster):

    def __init__(self, t_prof, chief_handle, eval_agent_cls):
        LocalMahjongH2HMaster.__init__(
            self,
            t_prof=t_prof,
            chief_handle=chief_handle,
            eval_agent_cls=eval_agent_cls,
        )
