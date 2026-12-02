"""Corre cada clase de prueba Selenium (JUnit 4) por separado y escribe report.json.

Uso: python3 ci/run_selenium.py <classpath>
Sale con error si algún resultado difiere de EXPECTED (ver README): el estado y, en las
fallas esperadas, también el motivo (excepción y método de WTSPage donde se corta).
"""
import json, os, pathlib, re, subprocess, sys, time

# Resultado esperado de cada prueba original, patrón del motivo de la falla y por qué. El CI falla si algo cambia.
EXPECTED = {
    "test01_ValidarTitulo": ("passed", "", ""),
    "test02_ValidarFecha": ("failed", r"^java\.lang\.AssertionError in WTSPage\.validarTextoFecha$",
                            "Asserts the page date contains a fixed year written in the test; the JSP prints the server's current date."),
    "test03_ValidarGIF": ("failed", r"^org\.openqa\.selenium\.TimeoutException: .*@id='congrats'.* in WTSPage\.validarGif$",
                          "Three bugs: the JSP renders id='conrgrats' (typo) and the Page Object waits for 'congrats'; "
                          "with the id fixed, getCssValue(\"url\") reads a CSS property that does not exist (the GIF is in "
                          "background); and in CI the 97 KB expected literal is replaced so javac can compile it."),
    "test04_ValidarTextoDeploy": ("failed", r"^java\.lang\.AssertionError in WTSPage\.validarTextoDeploy$",
                                  "The JSP has no pageEncoding: Tomcat reads the UTF-8 'ó' as ISO-8859-1, so the browser gets 'Ã³'."),
    "test05_ValidarClick": ("passed", "",
                            "Only checks that the button exists and accepts a click: the button does nothing and the test checks no result."),
}


def failure_message(out):
    """Exception line of JUnitCore's first failure plus the WTSPage method where it was thrown."""
    failure = out.partition("\n1) ")[2]
    lines = failure.splitlines()
    if len(lines) < 2:
        return ""
    frame = re.search(r"at main\.selenium\.pages\.(WTSPage\.\w+)\(", failure)
    return lines[1][:300] + (" in " + frame.group(1) if frame else "")


def run_url(env):
    """Enlace a la corrida de Actions; vacío fuera de Actions (no '//actions/runs/')."""
    keys = ("GITHUB_SERVER_URL", "GITHUB_REPOSITORY", "GITHUB_RUN_ID")
    return "{}/{}/actions/runs/{}".format(*map(env.get, keys)) if all(map(env.get, keys)) else ""


def as_expected(r):
    want, pattern, _ = EXPECTED.get(r["test"], ("?", "", ""))
    return r["status"] == want and (want == "passed" or bool(re.search(pattern, r["message"])))


# Autoprueba: una falla esperada por otro motivo (o en otro método) no cuenta como esperada.
_out = ("There was 1 failure:\n1) validarFecha(x)\njava.lang.AssertionError\n\tat org.junit.Assert.fail(Assert.java:87)\n"
        "\tat main.selenium.pages.WTSPage.validarTextoFecha(WTSPage.java:44)\n")
assert failure_message(_out) == "java.lang.AssertionError in WTSPage.validarTextoFecha"
assert as_expected({"test": "test02_ValidarFecha", "status": "failed", "message": failure_message(_out)})
assert not as_expected({"test": "test04_ValidarTextoDeploy", "status": "failed", "message": failure_message(_out)})
assert not as_expected({"test": "test02_ValidarFecha", "status": "failed",
                        "message": "org.openqa.selenium.WebDriverException: chrome not reachable"})
assert run_url({}) == "" and run_url({"GITHUB_SERVER_URL": "", "GITHUB_REPOSITORY": "o/r", "GITHUB_RUN_ID": "1"}) == ""
assert run_url({"GITHUB_SERVER_URL": "https://github.com", "GITHUB_REPOSITORY": "o/r", "GITHUB_RUN_ID": "1"}) == \
    "https://github.com/o/r/actions/runs/1"

cp = sys.argv[1]
tests = sorted(p.stem for p in pathlib.Path("src/main/webapp/selenium/test").glob("*.java"))
results = []
for t in tests:
    start = time.time()
    p = subprocess.run(["java", "-cp", cp, "org.junit.runner.JUnitCore", f"main.selenium.test.{t}"],
                       capture_output=True, text=True, timeout=300)
    out = p.stdout + p.stderr
    print(f"===== {t} (exit {p.returncode})\n{out[:4000]}")
    r = {"test": t, "status": "passed" if p.returncode == 0 else "failed",
         "seconds": round(time.time() - start, 1), "message": failure_message(out),
         "expected": EXPECTED.get(t, ("?",))[0], "why": EXPECTED.get(t, ("", "", ""))[2]}
    r["as_expected"] = as_expected(r)
    results.append(r)

report = {
    "commit": os.environ.get("GITHUB_SHA", "")[:7],
    "run_url": run_url(os.environ),
    "smoke": os.environ.get("SMOKE", ""),
    "gif_probe": os.environ.get("GIF_PROBE", ""),
    "tests": results,
}
text = json.dumps(report, indent=2, ensure_ascii=False)
# report.json se publica en la página: sin fechas ni horas de la corrida.
assert not re.search(r"\d{4}-\d{2}-\d{2}", text), "report.json no debe llevar fechas"
pathlib.Path("report.json").write_text(text, encoding="utf-8")

wrong = [r["test"] for r in results if not r["as_expected"]]
if wrong:
    sys.exit(f"Resultado distinto del esperado (estado o motivo) en: {', '.join(wrong)}")
