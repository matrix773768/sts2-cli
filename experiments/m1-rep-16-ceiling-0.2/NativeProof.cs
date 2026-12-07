using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using MegaCrit.Sts2.Core.Combat;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Merchant;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Models;
using MegaCrit.Sts2.Core.Rewards;
using SpireHost.Driver;

namespace SpireHost.Obs.Protocol;

// Read-only companion to official encoding. This object is written to the
// proof file, never into an Obs frame or to the model process.
internal static class NativeProof
{
    internal static object Extra(Decision decision, CombatState? combat)
    {
        var player = decision.Episode.Run.Players.Single();
        return new
        {
            turn = player.PlayerCombatState?.TurnNumber,
            round = combat?.RoundNumber,
            side = combat?.CurrentSide.ToString(),
            powers = player.Creature.Powers.Select(p => new {id = p.Id.Entry, amount = p.Amount}),
            relicState = player.Relics.Select(r => new {id = r.Id.Entry, counter = r.ShowCounter ? (int?)r.DisplayAmount : null,
                                                        state = PrimitiveFields(r, typeof(RelicModel))}),
            enemies = combat?.Enemies.Select(unit => new
            {
                id = unit.ModelId?.Entry, hp = unit.CurrentHp, maxHp = unit.MaxHp, block = unit.Block,
                next = unit.Monster?.NextMove?.Id,
                intents = unit.Monster?.NextMove?.Intents?.Select(intent => intent.GetType().Name),
                moves = unit.Monster?._moveStateMachine?.StateLog.Select(move => move.Id),
                state = unit.Monster == null ? null : PrimitiveFields(unit.Monster, typeof(MonsterModel)),
                powers = unit.Powers.Select(p => new {id = p.Id.Entry, amount = p.Amount})
            }),
            actions = decision.Actions.Select((action, row) => Action(action, row, player, combat)),
            selection = decision.Context is CardSelectContext s ? new
            {
                kind = s.Kind.ToString(), source = s.SourceModel?.Id.Entry, s.MinSelect, s.MaxSelect,
                s.CanSkip, s.Cancelable, s.PromptKey, s.InstanceCount, s.OptionCounts,
                picked = s.Picked.Select(card => Card(card, combat)),
                options = s.Options.Select(card => Card(card, combat)),
                physical = (decision.Source as ICardSelectHostView)?.RawOptions.Select(card => new
                {
                    deck = IndexOf(player.Deck.Cards, card),
                    ordinal = ((ICardSelectHostView)decision.Source!).OrdinalOf(card),
                    picked = s.Picked.Any(p => ReferenceEquals(p, card)),
                    card = Card(card, combat)
                })
            } : null
        };
    }

    // Host-only recorded actions can name the exact legal instance of a public
    // option. The prediction process cannot write or read this replay command.
    internal static void BeforeStep(Decision decision, int actionRow)
    {
        var path = Environment.GetEnvironmentVariable("CEILING02_HOST_PICK");
        if (path == null || !File.Exists(path))
            return;
        string[] command = File.ReadAllText(path).Trim().Split(',');
        File.Delete(path);
        if (command.Length != 3 || int.Parse(command[0]) != actionRow ||
            decision.Source is not ICardSelectHostView view || decision.Context is not CardSelectContext selection)
            throw new InvalidOperationException("Invalid CEILING replay-only physical selection command.");
        var player = decision.Episode.Run.Players.Single();
        int slot = int.Parse(command[2]);
        var refCard = command[1] switch
        {
            "deck" => player.Deck.Cards[slot],
            "battle" => CombatManager.Instance.DebugOnlyGetState()!._allCards[slot],
            _ => throw new InvalidOperationException("Unknown physical selection location.")
        };
        var action = decision.Actions[actionRow];
        var index = view.OrdinalOf(refCard);
        if (action.Verb.ToString() != "SelectCard" || index < 0 || action.Source.Index != index ||
            selection.Picked.Any(c => ReferenceEquals(c, refCard)) || !view.PreferInstance(refCard))
            throw new InvalidOperationException("Requested physical card is outside the selected legal class.");
    }

    private static object Action(LegalAction action, int row, Player player, CombatState? combat)
    {
        var source = action.Source;
        CardModel? card = source.Kind == RefKind.Card ? source.Card : null;
        var pcs = player.PlayerCombatState;
        var target = action.Target.Kind == RefKind.Creature ? action.Target.Creature : null;
        return new
        {
            row, verb = action.Verb.ToString(), kind = source.Kind.ToString(), source.Index,
            entity = card == null ? null : Card(card, combat),
            hand = card != null && pcs != null ? IndexOf(pcs.Hand.Cards, card) : -1,
            deck = card != null ? IndexOf(player.Deck.Cards, card) : -1,
            target = target != null && combat != null ? IndexOf(combat.Enemies, target) : -1,
            targetId = target?.ModelId?.Entry, targetIsPlayer = target != null && ReferenceEquals(target, player.Creature),
            coords = source.Kind == RefKind.MapPoint ? new[] {source.MapPoint.coord.col, source.MapPoint.coord.row} : null,
            option = source.Kind == RefKind.EventOption ? source.EventOption.TextKey : null,
            rest = source.Kind == RefKind.RestOption ? source.RestOption.OptionId : null,
            reward = source.Kind == RefKind.Reward ? RewardKey(source.Reward) : null,
            shop = source.Kind == RefKind.ShopEntry ? ShopKey(source.ShopEntry, combat) : null,
            potion = source.Kind == RefKind.PotionSlot ? player.GetPotionAtSlotIndex(source.Index)?.Id.Entry : null,
            alternative = source.Kind == RefKind.CardRewardAlt ? source.CardRewardAlt.OptionId : null,
            bundle = source.Kind == RefKind.Bundle && source.Object is IReadOnlyList<CardModel> cards
                ? cards.Select(c => Card(c, combat)) : null,
            relic = source.Kind == RefKind.TreasureRelic ? source.Relic.Id.Entry : null
        };
    }

    private static object RewardKey(Reward reward) => new
    {
        type = reward.RewardType.ToString(),
        amount = reward is GoldReward gold ? (int?)gold.Amount : null,
        id = reward switch { PotionReward p => p.Potion?.Id.Entry, RelicReward r => r.Relic?.Id.Entry,
                            SpecialCardReward c => c._card?.Id.Entry, _ => null }
    };

    private static object ShopKey(MerchantEntry entry, CombatState? combat) => new
    {
        type = entry.GetType().Name, cost = entry.Cost,
        card = entry is MerchantCardEntry c && c.CreationResult != null ? Card(c.CreationResult.Card, combat) : null,
        id = entry switch { MerchantRelicEntry r => r.Model?.Id.Entry, MerchantPotionEntry p => p.Model?.Id.Entry, _ => null }
    };

    private static object Card(CardModel card, CombatState? combat) => new
    {
        id = card.Id.Entry, level = card.CurrentUpgradeLevel, enchant = card.Enchantment?.Id.Entry,
        enchantAmount = card.Enchantment?.Amount, affliction = card.Affliction?.Id.Entry,
        instance = combat?._allCards.IndexOf(card), cost = card.EnergyCost.Canonical,
        x = card.EnergyCost.CostsX
    };

    private static int IndexOf<T>(IReadOnlyList<T> list, T value) where T : class
    {
        for (int i = 0; i < list.Count; i++)
            if (ReferenceEquals(list[i], value))
                return i;
        return -1;
    }

    private static Dictionary<string, object?> PrimitiveFields(object obj, Type stop)
    {
        var snapshot = new Dictionary<string, object?>();
        for (Type? t = obj.GetType(); t != null && t != stop; t = t.BaseType)
            foreach (var field in t.GetFields(BindingFlags.Instance | BindingFlags.Public |
                                              BindingFlags.NonPublic | BindingFlags.DeclaredOnly))
                if (field.FieldType.IsPrimitive || field.FieldType.IsEnum || field.FieldType == typeof(decimal))
                    snapshot[t.Name + "." + field.Name] = field.GetValue(obj);
        return snapshot;
    }
}
