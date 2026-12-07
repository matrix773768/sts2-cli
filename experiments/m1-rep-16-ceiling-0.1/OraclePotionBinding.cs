using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Models;
using CombatSolver;

namespace OfflineSearchHarness;

internal static class OraclePotionBinding
{
    internal static RealCombatAction Resolve(Player player, PlanAction action, Creature? target)
    {
        if (action.PotionSlot < 0 || action.PotionSlot >= player.PotionSlots.Count)
            throw new InvalidOperationException($"Invalid potion belt slot {action.PotionSlot}");
        PotionModel? potion = player.GetPotionAtSlotIndex(action.PotionSlot);
        if (potion is null || !string.Equals(potion.Id.Entry, action.PotionId, StringComparison.Ordinal))
            throw new InvalidOperationException($"Potion identity mismatch in belt slot {action.PotionSlot}");
        if (action.TargetCombatId.HasValue && target is null)
            throw new InvalidOperationException($"Unknown potion target ID {action.TargetCombatId}");
        Creature? effective = potion.TargetType is TargetType.Self or TargetType.AnyPlayer
            ? target ?? player.Creature : target;
        if (!potion.IsValidTarget(effective))
            throw new InvalidOperationException($"Illegal potion target for {action.PotionId}");
        return RealCombatAction.UsePotion(potion, effective);
    }
}
