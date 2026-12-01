"""Corre cada clase de prueba Selenium (JUnit 4) por separado y escribe report.json.

Uso: python3 ci/run_selenium.py <classpath>
Sale con error si algún resultado difiere de EXPECTED (ver README).
"""
import json, os, pathlib, subprocess, sys, time

# Resultado esperado de cada prueba de 2022 y por qué. El CI falla si algo cambia.
EXPECTED = {
    "test01_ValidarTitulo": ("passed", ""),
    "test02_ValidarFecha": ("failed", "Asserts the page date contains '2022'; the JSP prints the server's current date."),
    "test03_ValidarGIF": ("failed", "Three bugs: the JSP renders id='conrgrats' (typo) and the Page Object waits for 'congrats'; "
                          "with the id fixed, getCssValue(\"url\") reads a CSS property that does not exist (the GIF is in "
                          "background); and in CI the 97 KB expected literal is replaced so javac can compile it."),
    "test04_ValidarTextoDeploy": ("failed", "The JSP has no pageEncoding: Tomcat reads the UTF-8 'ó' as ISO-8859-1, so the browser gets 'Ã³'."),
    "test05_ValidarClick": ("passed", ""),
}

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
                    "seconds": round(time.time() - start, 1), "message": msg,
                    "expected": EXPECTED.get(t, ("?", ""))[0], "why": EXPECTED.get(t, ("?", ""))[1]})

report = {
    "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "commit": os.environ.get("GITHUB_SHA", "")[:7],
    "run_url": f"{os.environ.get('GITHUB_SERVER_URL', '')}/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}",
    "smoke": os.environ.get("SMOKE", ""),
    "gif_probe": os.environ.get("GIF_PROBE", ""),
    "tests": results,
}
pathlib.Path("report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

wrong = [r["test"] for r in results if r["expected"] != r["status"]]
if wrong:
    sys.exit(f"Resultado distinto del esperado en: {', '.join(wrong)}")
