from runtime import *
def main():
    names=("U5313","BXL32000","REP5","REP5_metadata","old_value","open_search")
    frozen={k:PIN[k] for k in names}
    for item in frozen.values():assets.verify(item)
    source=REPO/"experiments/m1-rep-12b-night/final-seal.json"
    seal=read(source);prior=seal["configs"][seal["challenger"]]
    for name in ("actor","value","binary"):assets.verify(prior[name])
    contract=dict(base="197525f542b845792e8cf1661ea16bb32a80c7b2",start=START,deadline=END,frozen=frozen,
        old_K1_seal=sha(source),domain="Ironclad A10 Act I; natural HP, B-XL@32000 / REP-5 outside",splits=SPLITS,
        presearch=dict(search_transitions=32,source_types=4,card_target_tries=8,pass_branches=1,control_transitions=64),
        probability="Use the native pre-draw count, capped at hand limit. Retained cards and reached public pins are certain. Unknown middle is uniform without replacement; once depleted, remaining draws from discard form a second independent pool. Conditional card gains are fixed per type. Integrate the maximum using the joint absence probability, never a sum of marginal gains. Approximations omit other new hand members, draw/on-shuffle hooks, conditional choices, and capacity changes. Missing setup uses raw W. Omitted types contribute pass; failed legal targets proxy W. Unknown enemy attack that cannot be priced proxies W.",
        settlement="Use guarded native turn start to pre-draw, skip other draws, bind one available card and its native legal targets. Probe only cloned states. Under guarded native EndTurn accept a following C; on reveal/choice use post-card publicly announced damage, clear block and mark future intents missing. Core-only victory HP precedes run-level healing. A copied synthetic terminal is a value estimate only. Every true terminal preserves native settlement.",
        allocation="Each candidate gets the same caps. Publicly certain types precede others, then printed max(damage,block), multiplicity, stable CardFact order. Interleave targets. Omitted groups remain in the probability denominators. Equal public successor features share a frozen forward; native physical candidates remain distinct.",
        alphas=[0,.1,.25,.5],selection="48 independent development worlds. Choose highest actual paired mean settlement HP among positive alphas, then higher win rate, then smaller alpha. Compare with alpha=0 and disclose whether it leads. Retain baseline by default; positive contender can proceed to independent testing for a precise estimate even if dev gain is unclear. Historical cases and confirmation excluded from selection.",
        formal_size="Before confirmation use measured gate full runs and wall remaining. Reserve 6 minutes archive + measured time for 48 (or 32) independent root worlds; choose from 4096/2048/1024/512/256/128/64. If time permits intermediate multiple of 16 to maximize coverage below 1024. Use paired contiguous completed subset only at physical safety margin. Compare 64-transition raw control in battle, also whole only if 4096 main pair affordable and spare.",
        inference="Source-world paired bootstrap, 3000 draws. HP per fight, Act I clear per registered world including truncated. Independent native action tapes verify all deployed outcomes.",
        worker="One shared 8 percent CPU cap, two efficiency cores, idle priority, CPU-only inference; no model training.")
    write(OUT/"protocol.json",contract)
if __name__=="__main__":main()

