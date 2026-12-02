#!/usr/bin/env bash
# Compiles and runs the 2022 Selenium tests against http://tomcat.example.com:8081/rps/
# and writes report.json. It runs inside the `selenium` image of compose.yaml
# (JDK 8, Maven, Python 3, Chromium and its ChromeDriver): docker compose run --build --rm selenium
set -euo pipefail
cd "$(dirname "$0")/.."

URL=http://tomcat.example.com:8081/rps/
for i in $(seq 1 60); do curl -fs -o /dev/null "$URL" && break; sleep 2; done
curl -fsS -o /dev/null "$URL"

# Maven does not compile src/main/webapp/selenium: build the classpath and use javac.
mvn -B -q dependency:build-classpath -Dmdep.outputFile=cp.txt
# WTSPage.java has a ~97 KB string literal (the GIF in base64) and javac rejects it
# ("constant string too long", limit 65535 bytes). Compile a copy where only that
# literal is replaced; the repository code stays as in 2022.
rm -rf selenium-src selenium-classes
cp -r src/main/webapp/selenium selenium-src && mkdir selenium-classes
sed -i -E 's#"url\(.data:image/gif;base64,[^"]*"#"GIF literal removed in CI (over 65535 bytes)"#' selenium-src/pages/WTSPage.java
javac -encoding UTF-8 -nowarn -cp "$(cat cp.txt)" -d selenium-classes $(find selenium-src -name '*.java') ci/GifProbe.java
CP="selenium-classes:$(cat cp.txt)"

# WebDriverManager 4.4.3 cannot resolve current ChromeDriver versions:
# seed its cache with the local ChromeDriver and pin that version.
VER=$(chromedriver --version | awk '{print $2}')
mkdir -p ~/.cache/selenium/chromedriver/linux64/"$VER"
cp "$(command -v chromedriver)" ~/.cache/selenium/chromedriver/linux64/"$VER"/
export JAVA_TOOL_OPTIONS="-Dwdm.chromeDriverVersion=$VER"

GIF_PROBE=$(java -cp "$CP" GifProbe | sed -n 's/^GIF_PROBE=//p')
export GIF_PROBE
echo "GIF probe: $GIF_PROBE"
python3 ci/run_selenium.py "$CP"
