from pathlib import Path
import json
import subprocess
import sys

root = Path(__file__).resolve().parent
schema = json.loads((root / "check.json").read_text(encoding="utf-8"))
command = [sys.executable if part == "{python}" else part for part in schema["command"]]

def run(fixture):
    return subprocess.run([*command, fixture, *schema["arguments"]], cwd=root,
                          capture_output=True, text=True, encoding="utf-8", timeout=45)

if __name__ == "__main__":
    if schema["setup"] == "dotnet":
        subprocess.run(["dotnet", "build", "--configuration", "Release", "--nologo"],
                       cwd=root, check=True, timeout=105)
    sample = run(schema["sample"])
    assert sample.returncode == 0, sample.stderr
    data = json.loads(sample.stdout)
    assert [[row["stockId"], row["available"], row["minimum"], row["firstShortDay"],
             [day["available"] for day in row["days"]]] for row in data["stock"]] == schema["expected"]
    assert len(data["stock"][0]["days"]) == 3
    invalid = run(schema["invalid"])
    assert invalid.returncode == 2 and invalid.stderr, invalid.stdout
    print("Sample and invalid input checks passed.")
