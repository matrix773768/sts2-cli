using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using HarmonyLib;
using MegaCrit.Sts2.Core.Combat;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Rngs;
using MegaCrit.Sts2.Core.Random;
using MegaCrit.Sts2.Core.Runs;
using SpireHost.Driver;

namespace SpireHost.Obs.Protocol;

// Separate original-game instrumentation for deterministic forced branches.
internal static class TurnProof
{
    private static readonly string? Output = Environment.GetEnvironmentVariable("CEILING02_HOST_C");
    private static bool installed;
    private static RunState? run;

    internal static void Install(Decision decision)
    {
        if (Output == null)
            return;
        run = decision.Episode.Run;
        if (installed)
            return;
        var turn = AccessTools.Method(typeof(CombatManager), "StartTurn") ?? throw new MissingMethodException("CombatManager.StartTurn");
        new Harmony("sts2-rep.ceiling-0.2.c-proof").Patch(turn,
            prefix: new HarmonyMethod(AccessTools.Method(typeof(TurnProof), nameof(BeforeStartTurn))));
        installed = true;
    }

    public static void BeforeStartTurn(CombatManager __instance)
    {
        var combat = __instance.DebugOnlyGetState();
        if (Output == null || run == null || combat == null || combat.CurrentSide.ToString() != "Player" || combat.RoundNumber < 2)
            return;
        var player = combat.Creatures.Select(c => c.Player).FirstOrDefault(p => p != null);
        if (player?.PlayerCombatState is not { } pcs)
            return;
        var data = new
        {
            round = combat.RoundNumber,
            hp = player.Creature.CurrentHp,
            maxHp = player.Creature.MaxHp,
            block = player.Creature.Block,
            energy = pcs.Energy,
            gold = player.Gold,
            potions = player.PotionSlots.Select(p => p?.Id.Entry),
            relics = player.Relics.Select(r => new { id = r.Id.Entry, counter = r.ShowCounter ? (int?)r.DisplayAmount : null }),
            runRng = Enum.GetValues<RunRngType>().ToDictionary(t => t.ToString(), t => RngState(run.Rng.GetRng(t))),
            playerRng = new
            {
                rewards = RngState(player.PlayerRng.Rewards), shops = RngState(player.PlayerRng.Shops),
                transformations = RngState(player.PlayerRng.Transformations),
                generation = RngState(player.PlayerRng.NonCombatGeneration)
            },
            powers = player.Creature.Powers.Select(p => new {id = p.Id.Entry, p.Amount}),
            enemies = combat.Enemies.Select(e => new { id = e.ModelId?.Entry, hp = e.CurrentHp,
                maxHp = e.MaxHp, block = e.Block, next = e.Monster?.NextMove?.Id,
                powers = e.Powers.Select(p => new {id = p.Id.Entry, p.Amount}) }),
            piles = pcs.AllPiles.ToDictionary(p => p.Type.ToString().ToLowerInvariant(),
                p => p.Cards.Select(c => new {id = c.Id.Entry, level = c.CurrentUpgradeLevel,
                    enchant = c.Enchantment?.Id.Entry, enchantAmount = c.Enchantment?.Amount,
                    affliction = c.Affliction?.Id.Entry, afflictionAmount = c.Affliction?.Amount,
                    instance = combat._allCards.IndexOf(c)})),
        };
        File.AppendAllText(Output, JsonSerializer.Serialize(data) + "\n");
    }

    private static object RngState(Rng rng)
    {
        var data = rng.ToSerializable();
        return new {data.counter, data.state0, data.state1, data.state2, data.state3};
    }
}
