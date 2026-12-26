using NUnit.Framework;
using NUnitLite;
using System.Diagnostics;
using System.Text.Json;
using System.Text;

public class Program {
 public static int Main(string[] args) => new AutoRun(typeof(Program).Assembly).Execute(args);
}

[TestFixture, NonParallelizable]
public class BankingTests {
 static string Root {
  get {
   var dir = new DirectoryInfo(AppContext.BaseDirectory);
   while(dir != null && !File.Exists(Path.Combine(dir.FullName,"bridge.py"))) dir=dir.Parent;
   return dir?.FullName ?? throw new DirectoryNotFoundException("bridge.py");
  }
 }
 Process bridge = null!;
 public static IEnumerable<TestCaseData> Cases() {
  foreach(var line in File.ReadLines(Path.Combine(Root,"Tests","cases.tsv")).Skip(1)){
   var v=line.Split('\t');
   yield return new TestCaseData(v[0],v[1],v[2],v[3]).SetName(v[0]+"_"+v[1]).SetCategory(v[0].Split('-')[1]).SetCategory(v[0]=="UT-OTP-033"?"SQLite":"Isolated");
  }
 }
 [OneTimeSetUp]
 public void Start(){
  var python = Path.Combine(Root,".venv",OperatingSystem.IsWindows()?"Scripts/python.exe":"bin/python");
  bridge=Process.Start(new ProcessStartInfo(python,"-u bridge.py"){
   UseShellExecute=false,WorkingDirectory=Root,RedirectStandardInput=true,RedirectStandardOutput=true,
   StandardInputEncoding=new UTF8Encoding(false),StandardOutputEncoding=Encoding.UTF8
  })!;
 }
 [TestCaseSource(nameof(Cases))]
 public void Check(string id,string operation,string input,string expected){
  bridge.StandardInput.WriteLine(JsonSerializer.Serialize(new[]{id,operation,input}));
  var line=bridge.StandardOutput.ReadLineAsync().WaitAsync(TimeSpan.FromSeconds(40)).GetAwaiter().GetResult();
  Assert.That(line,Is.Not.Null,"Python worker stopped");
  var response=JsonSerializer.Deserialize<string[]>(line!)!;
  Assert.That(response[0],Is.EqualTo(id));
  Assert.That(response[1],Is.EqualTo(expected),operation+" input="+input);
 }
 [OneTimeTearDown]
 public void Finish(){
  bridge.StandardInput.Close();
  if(!bridge.WaitForExit(60000)){bridge.Kill(true);Assert.Fail("Worker timeout");}
  Assert.That(bridge.ExitCode,Is.Zero);
  bridge.Dispose();
 }
}