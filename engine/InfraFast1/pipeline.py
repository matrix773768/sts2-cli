"""Frozen single-menu deployment and lossless collector transport."""
import gzip
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

from fast1_paths import ARMS, ASSET, BUILD, HERE, PANEL, RAW, REPO, WARM

sys.path.insert(0, str(HERE.parent / 'BoundaryProbe'))
import panels as p

os.environ.pop('REP12B_QUIET', None)
p.native.LOG = p.wire.LOG = RAW
j = p.orjson
ns = time.perf_counter_ns


def digest(value):
    return hashlib.sha256(j.dumps(value, option=j.OPT_SORT_KEYS)).hexdigest()


def selected(values, ends):
    eligible = [i for i, end in enumerate(ends) if not end.get('terminal') or end['hp'] > 0]
    return max(eligible or range(len(ends)), key=values.__getitem__)


class MenuRows(p.exact_score.PublicRows):
    """Reuse a card's existing table ID for repeated references within one public message."""
    def __init__(self):
        super().__init__()
        self.menu_ids={}

    def card(self,c):
        key=id(c)
        result=self.menu_ids.get(key)
        if result is None:
            result=super().card(c)
            self.menu_ids[key]=result
        return result


class Native:
    def __init__(self, exe, stream):
        self.tmp = tempfile.TemporaryDirectory(dir=RAW)
        self.work = Path(self.tmp.name)
        self.exe, self.stream, self.proc = exe, stream, None
        for name in ('capacity.bin', 'capacity.json'):
            shutil.copyfile(p.native.W/name, self.work/name)
        self.err = (self.work/'stderr').open('wb')

    def run(self, job, score, outer, clock, *, capture=False):
        if self.proc is None:
            if not self.stream:
                (self.work/'jobs.json').write_bytes(j.dumps([job]))
            env = dict(os.environ, REP6B_OUTSIDE=str(p.native.OUTSIDE))
            if capture and self.stream:
                env['FAST1_VERIFY_LOGITS']='1'
            self.proc = subprocess.Popen([self.exe,'stream' if self.stream else 'collect',REPO/'experiments',self.work],
                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err, cwd=REPO,
                  env=env,
                  creationflags=subprocess.CREATE_NO_WINDOW)
        proc = self.proc
        if self.stream:
            proc.stdin.write(j.dumps([job])+b'\n')
            proc.stdin.flush()
        menus, public = [], []
        while True:
            tick = ns()
            line = proc.stdout.readline()
            clock['pipe_read_and_native_ns'] += ns()-tick
            if not line:
                if proc.wait() or self.stream:
                    self.err.flush()
                    raise RuntimeError((self.work/'stderr').read_text(errors='replace')[-3000:])
                break
            if line.rstrip() == b'FAST1_EPISODE_READY':
                assert self.stream
                break
            if not line.startswith(b'{'):
                continue
            tick = ns()
            q = j.loads(line)
            clock['decode_ns'] += ns()-tick
            clock['request_bytes'] += len(line)
            if 'fast1_cards' in q:
                from row_fast import host_cards
                tick=ns()
                host_cards(q)
                clock['expand_cards_ns']+=ns()-tick
            if 'c_menu' in q:
                ans, values = score(q)
                menus.append((q['c_menu'], ans, values))
            else:
                tick = ns()
                ans = outer(q)
                clock['outside_ns'] += ns()-tick
            if capture:
                public.append((q, ans))
            tick = ns()
            response = j.dumps(ans)+b'\n'
            proc.stdin.write(response)
            proc.stdin.flush()
            clock['reply_ns'] += ns()-tick
            clock['reply_bytes'] += len(response)
        tick = ns()
        raw = (self.work/'episodes.json').read_bytes()
        clock['episode_bytes'] += len(raw)
        world, = j.loads(raw)
        clock['episode_read_decode_ns'] += ns()-tick
        if capture and self.stream:
            keys = ('open_actor_checks','open_logits_checked','actor_reference_ns','actor_fast_ns')
            clock.update(dict(zip(keys,j.loads((self.work/'actor-checks.json').read_bytes()),strict=True)))
            compact_checks=self.work/'compact-checks.json'
            if compact_checks.is_file():
                keys=('compact_board_checks','board_original_json_ns','board_compact_json_ns','board_check_expand_ns')
                clock.update(dict(zip(keys,j.loads(compact_checks.read_bytes()),strict=True)))
        pos = 0
        for m in world['search_log']:
            if 'chosen' not in m and 'score_only' not in m:
                continue
            opts, ans, scores = menus[pos]
            pos += 1
            if m.pop('fast1_echoed_options', False):
                m['options'] = opts
            elif capture:
                assert m['options'] == opts
            assert len(m['options']) == len(scores) == m['count'] and ans == m.get('chosen', m.get('score_only'))
        assert pos == len(menus)
        return world, menus, public

    def close(self):
        try:
            if self.proc:
                self.proc.stdin.close()
                try:
                    self.proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait()
                self.proc.stdout.close()
        finally:
            self.err.close()
            self.tmp.cleanup()


class Lane:
    def __init__(self, arm, mode, service=None, capture_tensors=False):
        self.arm, self.mode = arm, mode
        tag, name, pin = ARMS[arm]
        self.exe = ASSET/pin['path'] if mode=='original' else BUILD/'bin'/(name+'.exe')
        if mode=='pre-actor':
            self.exe=BUILD/'pre-actor-bin'/(name+'.exe')
        if mode=='compact':
            self.exe=BUILD/'compact-bin'/(name+'.exe')
        self.sc, self.outer = p.value(), p.native.scorer()
        self.worker = None
        self.proof_worker = None
        self.shapes = Counter()
        self.client = None
        self.deployment = 'reference'
        self.capture_tensors = capture_tensors
        self.indexed_rows = os.environ.get("TP6_SCORE_ROWS")
        self.score_cpu = os.environ.get("TP6_SCORE_PROFILE")
        self.indexed_input = None
        self.indexed_shadow = False
        if service:
            from batch_client import Client
            connection,self.deployment = service
            self.client = Client(connection)
        forward = self.sc.model.forward

        def measured(table, indices, groups):
            if self.indexed_shadow:
                # Check the exact tensor consumed by the frozen menu model,
                # including padding, with IDs interpreted in each local table.
                self.indexed_input = (indices.shape, groups, table[indices.long()].numpy().tobytes())
            self.shapes[indices.shape[0],indices.shape[1],groups] += 1
            y = None
            if self.deployment in ('reference','shadow'):
                tick = ns()
                cpu = time.thread_time_ns() if self.score_cpu else 0
                y = forward(table, indices, groups)
                if self.score_cpu:
                    self.clock['tp6_c_forward_cpu_ns'] += time.thread_time_ns()-cpu
                    self.clock['tp6_c_forward_calls'] += 1
                self.clock['c_forward_ns'] += ns()-tick
            if self.client or self.capture_tensors:
                from batch_client import compact
                start = ns()
                rows, ids = compact(table, indices)
                self.clock['c_compact_ns'] += ns()-start
                if self.capture_tensors and len(self.tensors)<32:
                    self.tensors.append((rows, ids, groups, y.numpy().copy()))
                if self.client:
                    tick = ns()
                    self.shadow = self.client.forward(rows,ids,groups,None if y is None else y.numpy())
                    self.clock['service_roundtrip_ns'] += ns()-tick
                    if y is None:
                        self.fallback_inputs = (table,indices,groups)
                        return p.torch.from_numpy(self.shadow.copy())
            return y
        self.sc.model.forward = measured
        self.reference_forward = forward

    def compact_values(self, ends, deck, *, indexed=None):
        rows = getattr(self.sc.local, "rows", None)
        if rows is None or len(rows.table) > 50000:
            rows = self.sc.local.rows = MenuRows()
        try:
            if indexed is None:
                return self.sc.values(ends, deck)
            return self.sc.values(ends, deck, indexed=indexed)
        finally:
            rows.menu_ids.clear()

    def score(self, query):
        ends = [o['end'] for o in query['c_menu']]
        self.shadow = None
        def forward_cost():
            return sum(self.clock[k] for k in ('c_forward_ns','c_compact_ns','service_roundtrip_ns'))
        previous = forward_cost()
        tick = ns()
        cpu = time.thread_time_ns() if self.score_cpu else 0
        previous_cpu = self.clock["tp6_c_forward_cpu_ns"] if self.score_cpu else 0
        batch = query.pop("_tp6_native_rows", None) if self.indexed_rows else None
        if batch is not None:
            from score_rows import same_score_bits
            if self.indexed_rows == "shadow":
                self.indexed_shadow = True
                try:
                    self.indexed_input = None
                    values = self.compact_values(ends, query["deck"])
                    reference_input = self.indexed_input
                    primary_rows = self.sc.local.rows
                    self.sc.local.rows = None
                    self.indexed_input = None
                    try:
                        candidate_values = self.compact_values(ends, query["deck"], indexed=batch)
                    finally:
                        self.sc.local.rows = primary_rows
                    assert self.indexed_input == reference_input and same_score_bits(values, candidate_values), (
                        "indexed native score disagrees with frozen input or score", query["room"])
                    self.clock["tp6_indexed_tensor_checks"] += 1
                    self.clock["tp6_indexed_score_checks"] += len(values)
                finally:
                    self.indexed_shadow = False
                    self.indexed_input = None
            else:
                values = self.compact_values(ends, query["deck"], indexed=batch)
            self.clock["tp6_indexed_menus"] += 1
            self.clock["tp6_indexed_card_rows"] += len(batch[0])
        elif self.mode=='compact':
            values = self.compact_values(ends, query["deck"])
        else:
            values = self.sc.values(ends, query['deck'])
        if self.score_cpu:
            self.clock["tp6_c_encode_other_cpu_ns"] += time.thread_time_ns()-cpu-(
                self.clock["tp6_c_forward_cpu_ns"]-previous_cpu)
        self.clock['c_encode_pack_other_ns'] += ns()-tick-(forward_cost()-previous)
        ans = selected(values, ends)
        hp = [float(b['hp']) for b in ends]
        terminal = [b.get('terminal') is True for b in ends]
        if self.capture_tensors and len(self.tensors) > len(self.tensor_meta):
            self.tensor_meta.append((hp, terminal, ans))
        if self.shadow is not None and self.deployment=='shadow':
            it = iter(self.shadow)
            alternative = [h if t else h-float(next(it)) for h,t in zip(hp,terminal)]
            self.clock['shadow_flips'] += selected(alternative,ends)!=ans
            self.clock['shadow_menus'] += 1
        if self.shadow is not None and self.deployment=='fallback':
            live = [i for i,b in enumerate(ends) if not terminal[i] or hp[i]>0] or list(range(len(ends)))
            order = sorted(live,key=values.__getitem__,reverse=True)
            if len(order)>1 and values[order[0]]-values[order[1]]<=1e-4:
                tick = ns()
                with p.torch.inference_mode():
                    it = iter(self.reference_forward(*self.fallback_inputs).tolist())
                values = [h if t else h-next(it) for h,t in zip(hp,terminal)]
                ans = selected(values,ends)
                self.clock['fallback_ns'] += ns()-tick
                self.clock['fallback_menus'] += 1
        self.fallback_inputs = None
        return ans, values

    def run(self, seed, capture=False, job=None, archive=None):
        if job is None:
            assert seed in PANEL or seed in WARM
            job = p.full(seed, infer=True, extended=True)
        req = dict(job, search=True, open=True, transition_limit=int(self.arm[1:]))
        self.clock, self.shapes = Counter(), Counter()
        self.tensors, self.tensor_meta = [], []
        clock = self.clock
        tick = ns()
        if self.mode == 'original':
            worker = Native(self.exe, False)
        else:
            if self.worker is None:
                self.worker = Native(self.exe, True)
            worker = self.worker
        try:
            world, menus, inputs = worker.run(req, self.score, self.outer, clock, capture=capture)
        finally:
            if self.mode == 'original':
                worker.close()
        assert world['world']==seed
        logs = world['search_log']
        score_digest = digest([(ans, vs) for _,ans,vs in menus])
        for m in logs:
            assert m['stats'].get('invalid',0)==0
        clock['search_generation_ns'] = sum(m['generation_ns'] for m in logs)
        clock['native_collect_wall_ns'] = ns()-tick
        check = ns()
        if job['task']=='A':
            compacted = p.native.compact(world)
            if self.mode in ('warm-proof','compact') and self.proof_worker is None:
                from proof_worker import ProofWorker
                self.proof_worker = ProofWorker(p)
            proof, = p.tape_audit.verify([compacted],p.AUDIT,
                        simulator=self.proof_worker.simulate if self.proof_worker else None)
            assert world['status'] in ('Death','Boss1Clear')
        else:
            f, = world['settled']
            audit, = p.sim([dict(job,open=True,search=False,force=[a[1] for a in f['actions']])],
                            ASSET / p.PIN['greedy']['path'] if 'greedy' in p.PIN else p.wire.TEACH)
            assert audit['settled']==world['settled']
            proof = audit['settled']
        clock['audit_ns'] = ns()-check
        h = dict(scores=score_digest,tape=digest(world['tape']),proof=digest(proof),
                 transitions=sum(m['stats']['steps'] for m in logs),queries=len(logs),
                 fights=len(world['settled']),status=world['status'],scored=len(menus))
        if archive:
            start = ns()
            scored = iter(menus)
            witnesses = []
            for m in logs:
                opts = m['options']
                row = dict(step=m['step'],turn=m['turn'],stats=m['stats'],reference=m['has_reference'],
                           paths=[o['actions'] for o in opts],terminal=[o['end'].get('terminal') is True for o in opts])
                if 'chosen' in m or 'score_only' in m:
                    _,choice,values = next(scored)
                    row.update(index=choice,values=values,deploy='chosen' in m)
                witnesses.append(row)
            assert next(scored,None) is None
            packet = dict(job=req,identity=h,world=compacted,proof=proof,menus=witnesses)
            path = RAW/'experience'/archive/f'{seed}.json.gz'
            path.parent.mkdir(parents=True,exist_ok=True)
            data = gzip.compress(j.dumps(packet),1,mtime=0)
            tmp = path.with_suffix('.partial')
            tmp.write_bytes(data)
            tmp.replace(path)
            clock['archive_bytes'] = len(data)
            clock['archive_ns'] = ns()-start
        elapsed = (ns()-tick)/1e9
        if capture:
            logs = [{k:v for k,v in m.items() if k not in ('generation_ns','inference_ns')} for m in logs]
            data = dict(input=inputs,menus=logs,scores=[vs for _,_,vs in menus],settled=world['settled'],
                        tape=world['tape'],proof=proof,summary=h)
            path = RAW/'acceptance'/self.arm/self.mode/f'{seed}.json.gz'
            path.parent.mkdir(exist_ok=True,parents=True)
            payload = j.dumps(data,option=j.OPT_SORT_KEYS)
            path.write_bytes(gzip.compress(payload,1,mtime=0))
            h['witness'] = hashlib.sha256(payload).hexdigest()
        if self.capture_tensors:
            import pickle
            path = RAW/'tensors'/f'{self.arm}-{seed}.pkl'
            path.parent.mkdir(exist_ok=True,parents=True)
            path.write_bytes(pickle.dumps(list(zip(self.tensors,self.tensor_meta,strict=True)),protocol=5))
        return dict(seed=seed,seconds=elapsed,identity=h,clock=clock,
                    shapes=[[a,b,c,n] for (a,b,c),n in self.shapes.items()],
                    menu_sizes=dict(Counter(m['count'] for m in logs)))

    def close(self):
        if self.worker:
            self.worker.close()
        if self.proof_worker:
            self.proof_worker.close()
        if self.client:
            self.client.close()
