using Mono.Cecil;
using Mono.Cecil.Cil;
using static Common;

static class SteamPatch
{
    public const string SteamTerrariaSha256 = "3b859a75165565703835b5fd34a0a05e289d4df4807ff8f15f5fd1ccc9a473bd";

    public static void Apply(ModuleDefinition m)
    {
        var init = Method(Type(m, "Terraria.Social.SocialAPI"), "Initialize", "System.Void",
                          "System.Nullable`1<Terraria.Social.SocialMode>");
        var ins = init.Body.Instructions;
        var dedServ = ins.Single(i => i.OpCode == OpCodes.Ldsfld && i.Operand is FieldReference f
                                      && f.DeclaringType.FullName == "Terraria.Main" && f.Name == "dedServ");
        var toClient = dedServ.Next;
        Require(toClient.OpCode == OpCodes.Brfalse_S || toClient.OpCode == OpCodes.Brfalse,
                "SteamPatch: SocialAPI.Initialize: no client branch after Main.dedServ");
        var client = (Instruction)toClient.Operand;
        var mode = client.Next;
        var ctor = mode?.Next;
        Require(client.OpCode == OpCodes.Ldarga_S && mode != null && mode.OpCode == OpCodes.Ldc_I4_1
                && ctor != null && ctor.OpCode == OpCodes.Call && ctor.Operand is MethodReference r
                && r.Name == ".ctor" && r.DeclaringType.FullName == "System.Nullable`1<Terraria.Social.SocialMode>",
                "SteamPatch: SocialAPI.Initialize: client default is not `new SocialMode?(Steam)`");
        mode.OpCode = OpCodes.Ldc_I4_0;
        mode.Operand = null;
        Console.WriteLine("SteamPatch: game client social mode Steam -> None");
    }
}
