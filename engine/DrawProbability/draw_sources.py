"""Produce fresh natural entrances for the isolated draw-only diagnostics."""
from draw_paths import BASE, OUT, RAW, read
import general_sources

START, SIZE = 4261500000, 1280

if __name__ == "__main__":
    source = read(BASE / "development-policy.json")
    old = [source["seeds"], *source["old_ranges"]]
    assert all(START+SIZE <= begin or begin+length <= START for begin,length in old)
    general_sources.OUT, general_sources.RAW, general_sources.DEVELOP = OUT, RAW, (START,SIZE)
    general_sources.pipeline.RAW = general_sources.p.native.LOG = general_sources.p.wire.LOG = RAW
    general_sources.p.torch.set_num_threads(1)
    general_sources.development(read(BASE / "train-entrances.json")["rooms"])
