"""Independently reread each atomic FULL completion with the legacy reader."""
import sys

from tp5_config import HERE, ROOT, read

sys.path.insert(0,str(HERE.with_name("throughput-3")))
import audit_host


if __name__=="__main__":
    audit_host.ROOT=ROOT
    if len(sys.argv)==2:
        jobs=[]
        for path in sorted(ROOT.glob("*/resources.json")):
            folder=path.parent
            receipts=list((folder/"jobs").glob("*.json"))
            assert len(receipts)==1,folder
            result=read(receipts[0])
            assert result["active_after"]==0
            if result["exit"]==0 and (folder/"result.json").is_file():
                jobs.append(folder.name)
            else:
                continue
        assert jobs
        sys.argv.extend([*jobs,"--workers","12"])
    audit_host.main()
