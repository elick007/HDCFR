from .LocalMahjongH2HMaster import LocalMahjongH2HMaster

try:
    import ray
    from .DistMahjongH2HMaster import DistMahjongH2HMaster

except ImportError:
    pass
