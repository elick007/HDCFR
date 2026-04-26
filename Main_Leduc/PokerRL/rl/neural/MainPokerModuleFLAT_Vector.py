import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from PokerRL.rl.neural.LayerNorm import LayerNorm


class MainPokerModuleFLATVector(nn.Module):
    """Feed-forward vector encoder for non-poker flat observations."""

    def __init__(self, env_bldr, device, mpm_args):
        super().__init__()
        self._env_bldr = env_bldr
        self._device = device
        self._args = mpm_args

        self.dropout = nn.Dropout(p=mpm_args.dropout)

        if mpm_args.deep:
            self.layer_1 = nn.Linear(in_features=env_bldr.pub_obs_size, out_features=mpm_args.dim)
            self.layer_2 = nn.Linear(in_features=mpm_args.dim, out_features=mpm_args.dim)
            self.layer_3 = nn.Linear(in_features=mpm_args.dim, out_features=mpm_args.dim)
        else:
            self.layer_1 = nn.Linear(in_features=env_bldr.pub_obs_size, out_features=mpm_args.dim)

        if self._args.normalize:
            self.norm = LayerNorm(mpm_args.dim)

        self.to(device)

    @property
    def output_units(self):
        return self._args.dim

    @property
    def device(self):
        return self._device

    def forward(self, pub_obses, range_idxs):
        if isinstance(pub_obses, list):
            pub_obses = torch.from_numpy(np.array(pub_obses)).to(self._device, torch.float32)
        elif not torch.is_tensor(pub_obses):
            pub_obses = torch.from_numpy(pub_obses).to(self._device, torch.float32)
        else:
            pub_obses = pub_obses.to(self._device, torch.float32)

        if self._args.dropout > 0:
            activate = lambda x: self.dropout(F.relu(x))
        else:
            activate = lambda x: F.relu(x)

        y = activate(self.layer_1(pub_obses))
        if self._args.deep:
            y = activate(self.layer_2(y) + y)
            y = activate(self.layer_3(y) + y)

        if self._args.normalize:
            y = self.norm(y)

        return y


class MPMArgsFLATVector:
    def __init__(self, deep=True, dim=128, dropout=0.0, normalize=True):
        self.deep = deep
        self.dim = dim
        self.dropout = dropout
        self.normalize = normalize

    def get_mpm_cls(self):
        return MainPokerModuleFLATVector
