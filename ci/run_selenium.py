"""Corre cada clase de prueba Selenium (JUnit 4) por separado y escribe report.json.

Uso: python3 ci/run_selenium.py <classpath>
Sale con error si algún resultado difiere de EXPECTED (ver README).
"""
import json, os, pathlib, subprocess, sys, time

EXPECTED = {}  # se completa tras la primera corrida real

cp = sys.argv[1]
tests = sorted(p.stem for p in pathlib.Path("src/main/webapp/selenium/test").glob("*.java"))
results = []
for t in tests:
    start = time.time()
    p = subprocess.run(["java", "-cp", cp, "org.junit.runner.JUnitCore", f"main.selenium.test.{t}"],
                       capture_output=True, text=True, timeout=300)
    out = p.stdout + p.stderr
    print(f"===== {t} (exit {p.returncode})\n{out[:4000]}")
    lines = out.splitlines()
    msg = ""
    for i, line in enumerate(lines):
        if line.startswith("1) ") and i + 1 < len(lines):
            msg = lines[i + 1][:300]
            break
    results.append({"test": t, "status": "passed" if p.returncode == 0 else "failed",
                    "seconds": round(time.time() - start, 1), "message": msg})

report = {
    "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "commit": os.environ.get("GITHUB_SHA", "")[:7],
    "run_url": f"{os.environ.get('GITHUB_SERVER_URL', '')}/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}",
    "smoke": os.environ.get("SMOKE", ""),
    "tests": results,
}
pathlib.Path("report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

wrong = [r["test"] for r in results if EXPECTED and EXPECTED.get(r["test"]) != r["status"]]
if wrong:
    sys.exit(f"Resultado distinto del esperado en: {', '.join(wrong)}")
