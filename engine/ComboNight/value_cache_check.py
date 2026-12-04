"""Exercise cache creation and recovery on two genuine tiny panels, with isolated paths."""
from identity import *
import tempfile,shutil
import fit_value as fit
with tempfile.TemporaryDirectory(dir=LOG) as tmp:
    root=Path(tmp);fit.OUT=root;fit.DATA=root
    for split in ("train","dev"):
        source=sorted((DATA/"g1"/split).glob("*.json.gz"))[0];target=root/"g1"/split/source.name
        target.parent.mkdir(parents=True);shutil.copyfile(source,target)
        record=read(DATA/"g1-index"/split/(source.name.removesuffix(".gz")))
        write(root/"g1-index"/split/"only.json",record)
        if split=="train":write(root/"check-inputs.json.gz",dict(shards=[dict(trajectory=record["files"][0])]))
    first,again=fit.Inventory(),fit.Inventory()
    fresh=fit.new_and_dev(first,"check","g1",8)
    restored=fit.new_and_dev(again,"check","g1",8)
    assert first.table==again.table and first.lookup==again.lookup
    for a,b in zip(fresh,restored):
        assert fit.torch.equal(a[0],b[0]) and fit.torch.equal(a[1],b[1]) and a[2:]==b[2:]
    write(OUT/"value-cache-parity.json",dict(train_C=len(fresh[0][0]),dev_C=len(fresh[1][0]),entities=len(first.table),bit_identical=True))
