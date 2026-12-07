using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Loader;
using System.Text.Json;
using MegaCrit.Sts2.Core.Combat;
using SpireHost.Driver;

namespace SpireHost.Obs.Protocol;

/// <summary>Offline-only import probe. Neither the solver nor this receipt is a policy input.</summary>
internal static class LiveHotRootProbe
{
    private static readonly string? Solver = Environment.GetEnvironmentVariable("CEILING01_ORACLE_SOLVER");
    private static readonly string? Output = Environment.GetEnvironmentVariable("CEILING01_ORACLE_RECEIPT");

    internal static void Capture(Decision decision, CombatState? combat)
    {
        if (Solver is null || Output is null || combat is null || File.Exists(Output))
            return;
        var wall = Stopwatch.StartNew();
        object proof;
        string phase = "load";
        try
        {
            string[] libs = (Environment.GetEnvironmentVariable("CEILING01_ORACLE_LIBRARIES") ?? "")
                .Split(Path.PathSeparator, StringSplitOptions.RemoveEmptyEntries);
            AssemblyLoadContext.Default.Resolving += (context, name) =>
            {
                if (!(name.Name?.StartsWith("STS2-RitsuLib", StringComparison.Ordinal) ?? false))
                    return null;
                return libs.Select(dir => Path.Combine(dir, name.Name + ".dll")).Where(File.Exists)
                    .Select(path => context.LoadFromAssemblyPath(path)).FirstOrDefault();
            };
            var solver = AssemblyLoadContext.Default.LoadFromAssemblyPath(Solver);
            phase = "capture";
            var builder = solver.GetType("CombatSolver.HotKernel.HotRootBuilder", throwOnError: true)!;
            var method = builder.GetMethod("BuildFromLive", BindingFlags.Public | BindingFlags.Static)!;
            var result = method.Invoke(null, new object[] { combat })!;
            var hot = result.GetType().GetProperty("RootState")!.GetValue(result)!;
            var hotType = hot.GetType();
            var player = decision.Episode.Run.Players.Single();
            proof = new
            {
                status = "imported_live_object",
                encounter = combat.Encounter?.Id.Entry,
                decision = decision.Kind.ToString(),
                importMs = wall.Elapsed.TotalMilliseconds,
                nativeHp = player.Creature.CurrentHp,
                nativeEnergy = player.PlayerCombatState?.Energy,
                nativeEnemies = combat.Enemies.Count,
                potionSlots = player.PotionSlots.Select(potion => potion?.Id.Entry),
                hot = new[] { "TotalCardCount", "EnemyCount", "PowerCount", "Energy", "PlayerTurnNumber" }
                    .ToDictionary(name => name, name => hotType.GetField(name)?.GetValue(hot)
                        ?? hotType.GetProperty(name)?.GetValue(hot) ?? throw new MissingMemberException(hotType.FullName, name)),
                coldSidecar = result.GetType().GetProperty("RootCold")!.GetValue(result) != null
            };
        }
        catch (Exception ex)
        {
            var cause = ex.GetBaseException();
            proof = new
            {
                status = cause is MissingMemberException or TypeLoadException
                    or FileNotFoundException ? "unavailable_interface" : "import_rejected",
                encounter = combat.Encounter?.Id.Entry,
                decision = decision.Kind.ToString(),
                phase,
                importMs = wall.Elapsed.TotalMilliseconds,
                error = cause.GetType().FullName,
                cause.Message,
                cause.StackTrace
            };
        }
        File.WriteAllText(Output, JsonSerializer.Serialize(proof) + "\n");
    }
}
