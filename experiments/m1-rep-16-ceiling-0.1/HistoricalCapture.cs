using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using MegaCrit.Sts2.Core.Combat;
using MegaCrit.Sts2.Core.Entities.Rngs;
using MegaCrit.Sts2.Core.Map;
using MegaCrit.Sts2.Core.Models;
using MegaCrit.Sts2.Core.Random;
using MegaCrit.Sts2.Core.Rooms;
using SpireHost.Driver;

namespace SpireHost.Obs.Protocol;

internal static class HistoricalCapture
{
    internal static readonly string? Seed = Environment.GetEnvironmentVariable("CEILING01_HOST_SEED");
    private static readonly string? Output = Environment.GetEnvironmentVariable("CEILING01_HOST_PRIVATE");

    internal static void BeforeDecision(Decision decision)
    {
        if (Output is null)
            return;

        var run = decision.Episode.Run;
        var player = run.Players.Single();
        var map = run.Map;
        var nodes = map.GetAllMapPoints().Concat(new[] { map.StartingMapPoint, map.BossMapPoint })
            .Distinct().OrderBy(p => p.coord.row).ThenBy(p => p.coord.col);
        var deck = player.Deck.Cards.Select(card => Card(card));
        var playerCombat = player.PlayerCombatState;
        var inCombat = CombatManager.Instance.IsInProgress && run.CurrentRoom is CombatRoom;
        var combat = inCombat ? ((CombatRoom)run.CurrentRoom!).CombatState : null;
        LiveHotRootProbe.Capture(decision, combat);
        var row = new
        {
            sequence = decision.Sequence,
            decision = decision.Kind.ToString(),
            decision.SubKind,
            context = decision.Context?.GetType().Name,
            eventOptions = (decision.Context as EventContext)?.Options.Select(option => new
            {
                option.Index, option.TextKey, option.Legal,
                relic = option.Relic?.Id.Entry,
                option.IsProceed
            }),
            actions = decision.Actions.Select(action => action.ToString()),
            source = decision.Source?.Name,
            seed = run.Rng.StringSeed,
            ascension = run.AscensionLevel,
            act = run.Act.Id.Entry,
            boss = run.Act.BossEncounter?.Id.Entry,
            floor = run.ActFloor,
            room = run.CurrentRoom?.ModelId?.Entry,
            player = new
            {
                hp = player.Creature.CurrentHp,
                maxHp = player.Creature.MaxHp,
                block = player.Creature.Block,
                player.Gold,
                deck,
                relics = player.Relics.Select(r => r.Id.Entry),
                potions = player.PotionSlots.Select(p => p?.Id.Entry),
                energy = playerCombat?.Energy,
                phase = playerCombat?.Phase.ToString(),
                piles = playerCombat?.AllPiles.Select(pile => new
                {
                    zone = pile.Type.ToString(),
                    cards = pile.Cards.Select((card, slot) => new { slot, card = Card(card, combat?._allCards.IndexOf(card)) })
                })
            },
            map = nodes.Select(point => new
            {
                col = point.coord.col,
                row = point.coord.row,
                type = point.PointType.ToString(),
                edges = point.Children.OrderBy(c => c.coord.row).ThenBy(c => c.coord.col)
                    .Select(child => new[] {child.coord.col, child.coord.row})
            }),
            enemies = combat?.Creatures.Where(creature => creature.Monster != null).Select(creature => new
            {
                id = creature.ModelId?.Entry,
                creature.CombatId,
                creature.CurrentHp,
                creature.MaxHp,
                creature.Block,
                intent = creature.Monster?.NextMove?.Id,
                powers = creature.Powers.Select(p => new {id = p.Id.Entry, p.Amount})
            }),
            runRng = Enum.GetValues<RunRngType>().ToDictionary(t => t.ToString(), t => RngState(run.Rng.GetRng(t))),
            playerRng = new
            {
                rewards = RngState(player.PlayerRng.Rewards),
                shops = RngState(player.PlayerRng.Shops),
                transformations = RngState(player.PlayerRng.Transformations),
                generation = RngState(player.PlayerRng.NonCombatGeneration)
            },
        };
        File.AppendAllText(Output, JsonSerializer.Serialize(row) + "\n");
    }

    private static object Card(CardModel card, int? instance = null) => new
    {
        instance, id = card.Id.Entry, upgrade = card.CurrentUpgradeLevel,
        enchantment = card.Enchantment?.Id.Entry, affliction = card.Affliction?.Id.Entry
    };

    private static object RngState(Rng rng)
    {
        var s = rng.ToSerializable();
        return new { s.counter, s.state0, s.state1, s.state2, s.state3 };
    }
}
