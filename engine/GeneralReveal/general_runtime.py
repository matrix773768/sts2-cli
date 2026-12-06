"""Reuse the exact SEARCH-1 native sidecar and the independent 12G replayer."""
from general_paths import RAW
from shared_runtime import Runtime as FrozenRuntime,p
import pipeline

class Runtime(FrozenRuntime):
    def __init__(self):
        super().__init__()
        pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
        RAW.mkdir(parents=True,exist_ok=True)
