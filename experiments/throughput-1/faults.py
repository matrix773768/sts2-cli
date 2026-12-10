"""Fail-closed transport, cache separation, and publication acceptance checks."""
import gzip
from io import BytesIO
import struct

from bench import Standard, proof_jobs, publish, query_for, validated
from client import Client, ProofTransportError, JSON, exact, request, request_frame, response
from tp1_entry import PREVIOUS, ROOT, open_pin, output, pin, read, save


def must_fail(name, types, function, ledger):
    try:
        function()
    except types as error:
        ledger[name] = str(error)
    else:
        raise AssertionError(f"{name} was accepted")


def raw_exchange(client, jobs, compact=True, window=8):
    payload = request(jobs, compact, window)
    ident, frame = request_frame(payload)
    client.start()
    client.send(frame)
    header = exact(client.proc.stdout, 68)
    length, = struct.unpack_from("<I", header)
    return ident, header + exact(client.proc.stdout, length + 24)


def native_reject(binary, frame, ledger, label):
    process = Client(binary, "tp1-pipe")
    try:
        process.start()
        process.send(frame)
        process.proc.stdin.close()
        assert process.proc.wait(timeout=15) == 2
        assert process.proc.stdout.read() == b""
        note = (process.work / "stderr").read_text(encoding="utf-8").strip()
        assert note
        ledger[label] = note
    finally:
        process.close()


def main():
    root = output()
    ready = read(PREVIOUS / "panel/panel.json")
    rows = ready["cases"]
    case = next(c for c in rows if c["expected"]["short_verified"] >= 4)
    other = next(c for c in rows if c["menu"]["seed"] != case["menu"]["seed"] and c["act"] == case["act"])
    binary = open_pin(read(ROOT / "verifier-bound/artifact.json")["binary"])
    scratch = root / "tmp" / "replay"
    scratch.mkdir()
    lab = Standard(scratch, open_pin(ready["binary"]), open_pin(ready["proof"]))
    client = None
    ledger = {}
    try:
        fight = read(PREVIOUS / "prod6b" / f"rep1-{case['id']:03}.json.gz")["proof"]
        query = query_for(case)
        actual, short = proof_jobs(case["menu"]["seed"], query, {"tape": fight["actions"]},
                                   {"b_receipts": fight["conditional_B"], "c_receipts": fight["conditional_C"]})
        jobs = [j | {"perf21_cache": True, "perf21_profile": True} for j in [actual, *short]]
        frozen = lab.check.check([actual, *short])
        assert len(frozen) > 4 and frozen[0] == fight["actual_proof"]
        client = Client(binary, "tp1-pipe")
        ident, wire = raw_exchange(client, jobs)
        decoded, _ = response(BytesIO(wire), ident, {})
        assert decoded == frozen
        duplicate, again = raw_exchange(client, jobs)
        assert ident == duplicate and response(BytesIO(again), duplicate, {})[0] == frozen
        ledger["exact_duplicate_request"] = ident.hex()

        must_fail("truncated_response_header", (ProofTransportError,),
                  lambda: response(BytesIO(wire[:16]), ident, {}), ledger)
        must_fail("truncated_response_payload", (ProofTransportError,),
                  lambda: response(BytesIO(wire[:-30]), ident, {}), ledger)
        must_fail("response_digest_mismatch", (ProofTransportError,),
                  lambda: response(BytesIO(wire[:68] + bytes([wire[68] ^ 1]) + wire[69:]), ident, {}), ledger)
        must_fail("response_request_mismatch", (ProofTransportError,),
                  lambda: response(BytesIO(wire), bytes(32), {}), ledger)

        bad = actual | {"outer_query": query | {"prefix": query["prefix"][:-1] + [65535]},
                        "perf21_cache": True, "perf21_profile": True}
        bad_id, bad_wire = raw_exchange(client, [bad])
        rejected, _ = response(BytesIO(bad_wire), bad_id, {})
        assert rejected[0]["status"] == "UnsupportedEntry" and rejected[0]["reason"] == "masked_or_absent_action"
        ledger["wrong_prefix_same_ancestor"] = rejected[0]["reason"]

        illegal = jobs[0] | {"paired_audit": [65535]}
        illegal_id, illegal_wire = raw_exchange(client, [illegal])
        illegal_rows, _ = response(BytesIO(illegal_wire), illegal_id, {})
        assert illegal_rows[0]["status"] == "illegal" and illegal_rows[0]["step"] == 0
        ledger["illegal_tape_coordinate"] = illegal_rows[0]["step"]

        other_fight = read(PREVIOUS / "prod6b" / f"rep1-{other['id']:03}.json.gz")["proof"]
        b, _ = proof_jobs(other["menu"]["seed"], query_for(other), {"tape": other_fight["actions"]},
                         {"b_receipts": [], "c_receipts": []})
        other_id, other_wire = raw_exchange(client, [b | {"perf21_cache": True, "perf21_profile": True}])
        other_rows, other_meter = response(BytesIO(other_wire), other_id, {})
        assert other_rows == [other_fight["actual_proof"]] and not other_meter["native"].get("ancestor_hits", 0)
        ledger["different_seed_cache_isolated"] = other_id.hex()

        recovery, raw = raw_exchange(client, jobs)
        assert response(BytesIO(raw), recovery, {})[0] == frozen
        client.proc.kill()
        client.proc.wait(timeout=10)
        must_fail("terminated_worker", (ProofTransportError,), lambda: client.check([actual]), ledger)
        replacement = Client(binary,"tp1-pipe")
        try:
            new_id, new_raw = raw_exchange(replacement, jobs)
            assert new_id == ident and response(BytesIO(new_raw), new_id, {})[0] == frozen
            ledger["restarted_worker_equal"] = new_id.hex()
        finally:
            replacement.close()

        _, frame = request_frame(request(jobs, True, 8))
        native_reject(binary, frame[:-10], ledger, "truncated_request")
        native_reject(binary, bytes(4), ledger, "invalid_body_length")
        native_reject(binary, frame[:4] + bytes(32) + frame[36:], ledger, "request_digest_mismatch")
        _, wrong = request_frame(request(jobs, True, 7))
        native_reject(binary, wrong, ledger, "bad_window")
        _, wrong = request_frame(request([jobs[0] | {"cache_key": "0"*64}], True, 8))
        native_reject(binary, wrong, ledger, "caller_supplied_cache_identity")
        _, malformed = request_frame(b"{")
        native_reject(binary, malformed, ledger, "malformed_request")

        fingerprint = validated(case, fight)
        must_fail("bad_public_state", (AssertionError, RuntimeError, ValueError),
                  lambda: validated(case, fight | {"entry": fight["entry"] | {
                      "source": fight["entry"]["source"] | {"gold": 987654321}}}), ledger)
        destination = root / "accepted" / "case.json.gz"
        destination.parent.mkdir()
        pending = destination.with_suffix(destination.suffix + ".interrupted.writing")
        pending.write_bytes(b"\x1f\x8b")
        assert list(destination.parent.glob("*.json.gz")) == []
        full_record = gzip.compress(JSON.dumps(dict(proof=fight, digest=fingerprint)), compresslevel=1, mtime=0)
        reference, first = publish(destination, full_record, fingerprint)
        duplicate_ref, second = publish(destination, full_record, fingerprint)
        assert first and not second and reference == duplicate_ref
        assert pending.is_file() and len(list(destination.parent.glob("*.json.gz"))) == 1
        must_fail("publication_fingerprint_mismatch", (ValueError,),
                  lambda: publish(destination, full_record, "0"*64), ledger)
        ledger["interrupted_shard_recovery"] = reference
        ledger["interrupted_fixture"] = pin(pending)
        save(root / "result.json", ledger)
        print("verified", len(ledger), "failure/recovery checks", flush=True)
    finally:
        if client is not None:
            client.close()
        lab.close()


if __name__ == "__main__":
    main()
