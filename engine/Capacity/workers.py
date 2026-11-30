"""One synchronous policy generation across ordered episode shards."""
import json
import shutil
import subprocess


class Workers:
    def __init__(self, exe, exp, directory, count):
        self.exe,self.exp,self.directory=exe,exp,directory
        self.dirs=[directory/f"worker-{i}" for i in range(count)]
        self.processes=[]

    def publish(self):
        for i,d in enumerate(self.dirs):
            d.mkdir(exist_ok=True)
            for filename in ("capacity.bin","capacity.json"):
                shutil.copyfile(self.directory/filename,d/filename)
            if i==len(self.processes):
                p=subprocess.Popen([self.exe,"worker",self.exp,d],stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE,text=True)
                self.processes.append(p)
            else:
                self.send(i,"reload")

    def send(self,i,command):
        p=self.processes[i]
        p.stdin.write(command+"\n")
        p.stdin.flush()

    def collect(self,jobs):
        count=min(len(jobs),len(self.processes))
        for i,d in enumerate(self.dirs[:count]):
            shard=jobs[len(jobs)*i//count:len(jobs)*(i+1)//count]
            (d/"jobs.json").write_text(json.dumps(shard),encoding="utf8")
            self.send(i,"run")
        for p in self.processes[:count]:
            if p.stdout.readline().strip()!="done":
                raise RuntimeError("collector stopped before completing its shard")
        return self.dirs[:count]

    def close(self):
        for p in self.processes:
            p.stdin.close()
        for p in self.processes:
            if p.wait():raise RuntimeError("collector exited unsuccessfully")
