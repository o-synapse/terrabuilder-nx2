using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Security.Cryptography;

var path = args[0];
var asm = AssemblyDefinition.ReadAssembly(path);
var m = asm.MainModule;
Console.WriteLine($"{Path.GetFileName(path)} mvid={m.Mvid}");

var relogic = m.Resources.OfType<EmbeddedResource>().FirstOrDefault(r => r.Name == "Terraria.Libraries.ReLogic.ReLogic.dll");
if (relogic != null)
    Console.WriteLine("ReLogic.dll sha256=" + Convert.ToHexString(SHA256.HashData(relogic.GetResourceData())).ToLowerInvariant());

foreach (var r in m.Resources.OfType<EmbeddedResource>().Where(r => r.Name.Contains("Steam", StringComparison.OrdinalIgnoreCase)))
    Console.WriteLine("resource: " + r.Name);

var all = m.GetTypes().ToList();
Console.WriteLine("types in Terraria.Social.Steam: " + all.Count(t => t.Namespace.StartsWith("Terraria.Social.Steam")));

void Dump(MethodDefinition md)
{
    Console.WriteLine($"\n== {md.FullName}");
    if (!md.HasBody) { Console.WriteLine("  (no body)"); return; }
    foreach (var i in md.Body.Instructions)
        Console.WriteLine($"  {i}");
}

var wanted = args.Skip(1).DefaultIfEmpty("Terraria.Social.SocialAPI::Initialize").ToList();
foreach (var w in wanted)
{
    var parts = w.Split("::");
    var t = all.FirstOrDefault(x => x.FullName == parts[0]);
    if (t == null) { Console.WriteLine($"\n== {w}: type not found"); continue; }
    foreach (var md in t.Methods.Where(x => x.Name == parts[1]))
        Dump(md);
}

Console.WriteLine("\n== callers of SocialAPI.Initialize");
foreach (var t in all)
    foreach (var md in t.Methods.Where(x => x.HasBody))
        if (md.Body.Instructions.Any(i => i.Operand is MethodReference mr && mr.DeclaringType.FullName == "Terraria.Social.SocialAPI" && mr.Name == "Initialize"))
            Console.WriteLine("  " + md.FullName);
