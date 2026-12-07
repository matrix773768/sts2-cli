using System;
using System.Linq;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.ValueProps;
using SpireHost.Driver;

namespace SpireHost.Obs.Protocol;

internal static class RuleFixture
{
    internal static Scenario? Read()
    {
        string? text = Environment.GetEnvironmentVariable("CEILING02_RULE_FIXTURE");
        if (text is null)
            return null;
        string[] input = text.Split(',');
        if (input.Length != 3 || (input[0] is not ("shinies" or "hard_to_kill")) ||
            !int.TryParse(input[1], out int goldOrBlock) || goldOrBlock is < 0 or > 99 ||
            !int.TryParse(input[2], out int upgrade) || upgrade is < 0 or > 1)
            throw new ArgumentException("Invalid CEILING02_RULE_FIXTURE");
        return new Scenario
        {
            Name = "CEILING02 isolated rule fixture",
            Setup = async ctx =>
            {
                ScenarioTools.SetGold(ctx, input[0] == "shinies" ? goldOrBlock : 99);
                await ScenarioTools.JumpToEncounter(ctx, "SHRINKER_BEETLE_WEAK");
                await ctx.Quiescence();
                var enemy = ScenarioTools.CombatState(ctx).Enemies.Single();
                if (input[0] == "hard_to_kill")
                {
                    await ScenarioTools.ApplyPower(ctx, "HARD_TO_KILL_POWER", 2, enemy);
                    if (goldOrBlock > 0)
                        await CreatureCmd.GainBlock(enemy, goldOrBlock, ValueProp.Unpowered, null);
                }
                await ScenarioTools.AddCard(ctx, input[0] == "shinies" ? "MY_SHINIES" : "STRIKE_IRONCLAD",
                                            upgrades: upgrade);
            }
        };
    }
}
