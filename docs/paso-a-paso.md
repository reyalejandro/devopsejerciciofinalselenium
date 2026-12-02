# Paso a paso: cómo se arma este proyecto de 0 a 100

Esta guía es para alguien que no conoce el proyecto y quiere reconstruirlo archivo por archivo. Tiene dos partes:

- **Parte A, el código original** (ejercicio final del curso de DevOps de Tsoft): la app JSP, el `pom.xml`, el `jenkinsfile` y las pruebas Selenium. Sigue el orden real de los commits.
- **Parte B, lo agregado más tarde:** Docker, Compose, los scripts de `ci/`, GitHub Actions y la página. No cambia ningún archivo original.

Cada comando y cada salida de esta guía salen del código del repo, de `git log` o del log de una corrida real del CI.

## Requisitos

| Para | Qué instalar | Para qué |
|---|---|---|
| Parte A (como en el original) | JDK 8 y Maven | Compilar y empaquetar el WAR (`pom.xml` pide Java 1.8) |
| | Jenkins con los plugins Pipeline, Git, SonarQube Scanner y Deploy to container | Correr el `jenkinsfile` |
| | Un servidor SonarQube y un Tomcat 8 con un usuario del Manager que pueda desplegar | El análisis y el destino del deploy |
| | Chrome | Las pruebas Selenium abren Chrome headless; WebDriverManager baja el driver |
| Parte B (reproducción) | Git y Docker con Compose | Todo lo demás (JDK, Maven, Tomcat, Chromium, Python) corre dentro de contenedores |
| CI y página | El repo en GitHub, con Pages configurado para publicar desde GitHub Actions | Correr `ci.yml` y `pages.yml` |

La Parte B no necesita Java, Maven ni Chrome instalados en la máquina.

---

## Parte A: el proyecto original

### Paso 1. La app web mínima: `pom.xml`, `web.xml` e `index.jsp`

Primer commit (`init`). Son los tres archivos que hacen falta para que Maven arme un WAR que Tomcat pueda servir:

- [`pom.xml`](../pom.xml) con `<packaging>war</packaging>`. Por eso `mvn package` produce un `.war` y no un `.jar`.
- [`src/main/webapp/WEB-INF/web.xml`](../src/main/webapp/WEB-INF/web.xml): el descriptor de la app; sólo declara el nombre.
- [`src/main/webapp/index.jsp`](../src/main/webapp/index.jsp): la página. Imprime un título, un texto, la fecha del servidor (`new java.util.Date()`), un botón y un `div` con un GIF en CSS.

Maven toma todo lo que está en `src/main/webapp` y lo pone en la raíz del WAR.

```bash
mvn clean package
```

Salida esperada: `BUILD SUCCESS` y un `.war` en `target/`.

### Paso 2. Personalizar la página

Mismo día, tres commits sobre `index.jsp`: el título pasa de «Hello World» a «Hola TSOFT», «Hola TSOFT!» y por último «Hola TSOFT!!». Ese es el texto que después valida `test01`.

### Paso 3. El pipeline: `jenkinsfile`

Commit «commit jenkinsfile». Es un pipeline declarativo con la herramienta Maven llamada `maven` y estos stages:

1. **Checkout Code:** `checkout` con `GitSCM`, rama `main`, credencial `githubaccess`.
2. **Code Analysis:** `withSonarQubeEnv(credentialsId: 'token_sonar', installationName: 'sonar_scanner')` y adentro `mvn clean test`.
3. **Compile Code:** `mvn clean compile`.
4. **Code Unit Test:** `mvn clean test`. El repo no tiene `src/test`, así que no corre ninguna prueba.
5. **Code Package:** `mvn clean package`.
6. **Code Deploy:** plugin Deploy to container, adaptador `tomcat8`, credencial `tomcat-user`, contexto `rps`, archivo `**/*.war`.

Para que corra, Jenkins tiene que tener configurados con esos mismos nombres: la herramienta `maven`, el servidor SonarQube `sonar_scanner` y las credenciales `githubaccess`, `token_sonar` y `tomcat-user`. Los secretos quedan en Jenkins y el `jenkinsfile` sólo los nombra por ID.

Salida esperada: los seis stages en verde y la app en `http://<host-del-tomcat>:8081/rps/`. En el repo el host quedó reemplazado por `tomcat.example.com`.

Más tarde se agregó un séptimo stage, **Code Continuous Test**, primero con el bloque `steps` vacío y en el commit siguiente con `echo ''` (en un pipeline declarativo `steps` no puede estar vacío). Las pruebas nunca se ejecutaron desde ahí.

### Paso 4. Las pruebas Selenium

Llegan en los commits siguientes. El orden en que conviene crear los archivos es de lo general a lo particular, porque cada uno usa al anterior:

1. [`selenium/base/TestBase.java`](../src/main/webapp/selenium/base/TestBase.java): `@BeforeClass` llama a `WebDriverManager.chromedriver().setup()`; `@Before` abre Chrome headless, fija esperas de 5 segundos y entra a `http://tomcat.example.com:8081/rps/`; `@After` cierra el navegador.
2. [`selenium/base/SeleniumBase.java`](../src/main/webapp/selenium/base/SeleniumBase.java): envoltorios de acciones (`findElmnt`, `clickear`, `obtenerTexto`) y **esperas explícitas** con `WebDriverWait`.
3. [`selenium/pages/WTSPage.java`](../src/main/webapp/selenium/pages/WTSPage.java): el **Page Object**. Guarda los localizadores (`//h2`, `//p[1]`, `//p[2]`, `//button`, `//div[@id='congrats']`) y una validación por cada elemento.
4. [`selenium/test/test01` a `test05`](../src/main/webapp/selenium/test): una clase JUnit por validación. Cada una sólo crea `WTSPage` y llama a un método.

Junto con las pruebas, el `pom.xml` sumó JUnit 4.13.2, Selenium 3.141.59, WebDriverManager 4.4.3 y SLF4J. Lo que muestra el historial de esos commits:

- La primera subida dejó las pruebas en una carpeta `selenium/` en la raíz y reemplazó el `pom.xml` por el de otro proyecto (empaquetado `jar`). En los commits siguientes la carpeta se movió a `src/main/webapp/selenium` y el `pom.xml` volvió a `war`, pero ya sin la dependencia `servlet-api` ni el `finalName` del primero. Por eso el WAR se llama `Prueba-0.0.1-SNAPSHOT.war` y el contexto `/rps` lo pone el deploy.
- En esa misma subida llegó el [`index.jsp` de la raíz](../index.jsp), una copia anterior que no se empaqueta.
- Un commit posterior cambió `TestBase` para abrir Chrome en modo headless.

En el original no se ejecutaban: Maven no compila nada que esté en `src/main/webapp`, y el stage de pruebas quedó con `echo ''`. Más tarde se vio que tampoco compilaban (ver [«Qué salió mal» en el README](../README.md#qué-salió-mal-y-cómo-lo-resolví)).

### Paso 5. Ajustes finales

- El stage «Code Analysis» pasó a `mvn sonar:sonar` y en el commit siguiente volvió a `mvn clean test`. Así quedó: abre el entorno de SonarQube pero no manda el análisis.
- Se corrigió la regla CSS del GIF en los dos `index.jsp`. En el que se empaqueta, la regla quedó `#congrats` pero el `div` siguió como `conrgrats`, así que el GIF no se ve y `test03` no encuentra el elemento.
- Un último commit tocó el `jenkinsfile`: ahí termina el trabajo original.

---

## Parte B: la reproducción agregada después

El objetivo es correr el mismo flujo (empaquetar, desplegar en Tomcat y probar con Selenium) sin un Jenkins, un SonarQube ni un Tomcat propios. Se usan los mismos archivos originales sin modificarlos.

### Paso 6. `Dockerfile`: tres imágenes en un solo archivo

[`Dockerfile`](../Dockerfile) multi-stage:

1. **`build`** (`maven:3-amazoncorretto-8-debian`): copia `pom.xml` y `src`, borra `src/main/webapp/selenium` y corre `mvn -B -q package`. Se borran las pruebas porque, al estar en `src/main/webapp`, terminarían dentro del WAR y Tomcat serviría los `.java` como archivos.
2. **`selenium`** (la misma base): instala `chromium`, `chromium-driver`, `python3` y `curl` desde una instantánea fija de los repositorios de Debian (snapshot.debian.org), así una actualización de Debian no cambia el Chromium de una corrida a otra, y le pasa a Chromium `--no-sandbox --disable-dev-shm-usage`, que hacen falta dentro de un contenedor. Su comando es `bash ci/selenium.sh`.
3. **Tomcat** (`tomcat:9.0-jdk8-temurin`, la última etapa y por eso la imagen por defecto): cambia el puerto a 8081 (el de la URL de las pruebas), crea el usuario `tomcat`, copia el WAR como `rps.war` (contexto `/rps`, como el deploy original) y corre con ese usuario, no como root.

Las imágenes base están fijadas por digest. Se usa Tomcat 9.0 porque Tomcat 8.5 ya no tiene soporte; 9.0 sigue siendo Java 8 y `javax.servlet`.

### Paso 7. `compose.yaml`: Tomcat y las pruebas juntos

[`compose.yaml`](../compose.yaml) define dos servicios:

- `tomcat`: la imagen por defecto del `Dockerfile`, publicada en `127.0.0.1:8081` (sólo accesible desde esta máquina) y con el alias de red `tomcat.example.com`. Así las pruebas originales encuentran el host que tienen escrito sin cambiar una línea.
- `selenium`: la etapa `selenium`, depende de `tomcat` y monta el repo en `/work`. Las variables `GITHUB_*` y `SMOKE` sólo tienen valor en GitHub Actions y van al encabezado de `report.json`.

Dos archivos más acompañan este paso: [`.gitignore`](../.gitignore) ignora lo que generan las pruebas en la carpeta montada (`cp.txt`, `selenium-src/`, `selenium-classes/`, `report.json`, `page.html`, `target/`), y [`.gitattributes`](../.gitattributes) fuerza fin de línea LF en los `.sh`, para que un clon en Windows no le pase a bash un script con CRLF.

### Paso 8. `ci/selenium.sh`: compilar y correr las pruebas

[`ci/selenium.sh`](../ci/selenium.sh), en orden:

1. Espera hasta 2 minutos a que `http://tomcat.example.com:8081/rps/` responda.
2. `mvn dependency:build-classpath` escribe en `cp.txt` el classpath con Selenium, JUnit y WebDriverManager.
3. Copia las pruebas a `selenium-src/`, reemplaza con `sed` el literal de 97 KB de `WTSPage.java` y las compila con `javac` en `selenium-classes/` (creada antes con `mkdir`).
4. Copia el ChromeDriver de Debian a la caché de WebDriverManager y fija esa versión con `-Dwdm.chromeDriverVersion`.
5. Corre `GifProbe` (paso 10) y después `run_selenium.py` (paso 9).
6. Al salir, aunque algo falle, le devuelve al dueño del clon lo que escribió en la carpeta montada: el contenedor corre como root y, si no, `cp.txt`, `selenium-*/` y `report.json` quedarían a nombre de root.

Los dos `mvn` (este y el del `Dockerfile`) reintentan las descargas: Maven Central a veces responde 429 o 503.

### Paso 9. `ci/run_selenium.py`: resultado esperado y `report.json`

[`ci/run_selenium.py`](../ci/run_selenium.py) corre cada clase con `org.junit.runner.JUnitCore`, guarda estado, tiempo y motivo de la falla en `report.json` y **termina con error si algo difiere del esperado**. El diccionario `EXPECTED` fija que `test01` y `test05` pasan (`test05` sólo comprueba que el botón acepte el clic: el botón no hace nada) y que `test02`, `test03` y `test04` fallan, cada una con un patrón del motivo: la excepción y el método de `WTSPage` donde corta. Así una prueba que falle por otra causa (por ejemplo, Chrome que no arranca) no cuenta como esperada.

Antes de correr nada, el script se prueba a sí mismo con `assert`: un mensaje de falla de ejemplo tiene que contar como esperado para `test02` y no para `test04`, y el enlace a la corrida (`run_url`) queda vacío fuera de GitHub Actions. Antes de escribir `report.json` comprueba que no lleve fechas: el archivo se publica en la página.

### Paso 10. `ci/GifProbe.java`: la evidencia de `test03`

[`ci/GifProbe.java`](../ci/GifProbe.java) abre la página, corrige el `id` sólo en el navegador (`conrgrats` a `congrats`) y muestra qué leería `validarGif()`. Sirve para probar que `test03` seguiría fallando aunque se arreglara el typo.

### Paso 11. Correrlo todo con un comando

```bash
git clone https://github.com/reyalejandro/jenkins-sonarqube-tomcat-selenium.git
cd jenkins-sonarqube-tomcat-selenium
docker compose run --build --rm selenium
```

Construye las imágenes, levanta Tomcat (Compose lo arranca por el `depends_on`) y corre `ci/selenium.sh`. Salida esperada, recortada del log de una corrida real:

```text
GIF probe: With the id fixed in the browser, getCssValue("url") returns "" and getCssValue("background-image") starts with url("data:image/gif;base64,R0lGODlhu...
===== test01_ValidarTitulo (exit 0)
OK (1 test)
===== test02_ValidarFecha (exit 1)
java.lang.AssertionError
===== test03_ValidarGIF (exit 1)
org.openqa.selenium.TimeoutException: Expected condition failed: waiting for presence of element located by: By.xpath: //div[@id='congrats'] ...
===== test04_ValidarTextoDeploy (exit 1)
java.lang.AssertionError
===== test05_ValidarClick (exit 0)
OK (1 test)
```

El comando termina con código 0 porque los cinco resultados coinciden con `EXPECTED`. Si alguno cambia, termina con `Resultado distinto del esperado (estado o motivo) en: …`. Los resultados quedan en `report.json`.

### Paso 12. Probar a mano

Tomcat queda levantado después del comando anterior:

```bash
curl -s http://localhost:8081/rps/ | grep "Hola TSOFT"       # la página desplegada
curl -sI http://localhost:8081/rps/ | grep -i content-type    # Content-Type: text/html;charset=ISO-8859-1
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8081/rps/selenium/base/TestBase.java   # 404
docker compose exec -T tomcat id -u                           # distinto de 0 (en el CI dio 999)
docker compose down
```

El `charset=ISO-8859-1` explica `test04`: la JSP no declara `pageEncoding`, así que la «ó» llega como «Ã³».

### Paso 13. El CI: `.github/workflows/ci.yml`

[`ci.yml`](../.github/workflows/ci.yml) corre en cada push a `main`, en cada pull request y a mano (`workflow_dispatch`). Tiene permisos `contents: read`, cancela la corrida anterior de la misma rama y las actions están fijadas por SHA. Pasos:

1. `actions/checkout` sin guardar credenciales.
2. `docker compose build`.
3. `docker compose up -d tomcat` y en el runner `127.0.0.1 tomcat.example.com` en `/etc/hosts`, para usar la misma URL que las pruebas.
4. **Smoke test con curl:** la página contiene «Hola TSOFT» y «Clickeame», `TestBase.java` da 404 y Tomcat no corre como root. Deja en el log el `Content-Type`, los bytes de la «ó» (`303 263` con `od -c`) y la fecha. El resumen va a la variable `SMOKE`.
5. `docker compose run --build --rm selenium`, el mismo comando del paso 11.
6. Los logs de Tomcat y `actions/upload-artifact` con `report.json` (artefacto `ci-report`), aunque falle algo.

Para comprobarlo después de un push:

```bash
gh run list -R reyalejandro/jenkins-sonarqube-tomcat-selenium -w CI -L 1
gh run watch <id> -R reyalejandro/jenkins-sonarqube-tomcat-selenium --exit-status
```

### Paso 14. La página: `site/index.html` y `.github/workflows/pages.yml`

- [`site/index.html`](../site/index.html) es una página estática en inglés que explica el proyecto y carga `report.json` con `fetch` para mostrar el último reporte del CI.
- [`pages.yml`](../.github/workflows/pages.yml) arranca con `workflow_run` cuando termina el CI. Sólo publica si la corrida fue un push a `main` de este repo y terminó bien: baja el `report.json` de esa misma corrida dentro de `site/` y lo publica con `actions/upload-pages-artifact` y `actions/deploy-pages`. No vuelve a correr el CI, así que la página y el badge muestran la misma corrida.
- En la configuración del repo, Pages tiene que publicar desde GitHub Actions.

Para comprobarlo:

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://reyalejandro.github.io/jenkins-sonarqube-tomcat-selenium/   # 200
```

---

## Errores en el camino

Están en una sola fuente: la sección [«Qué salió mal y cómo lo resolví» del README](../README.md#qué-salió-mal-y-cómo-lo-resolví).

## Lista final de comprobación

- `docker compose run --build --rm selenium` termina con código 0 y `report.json` tiene `"as_expected": true` en las cinco pruebas.
- `http://localhost:8081/rps/` muestra «Hola TSOFT!!» y `/rps/selenium/base/TestBase.java` da 404.
- La última corrida del CI en `main` está en verde.
- https://reyalejandro.github.io/jenkins-sonarqube-tomcat-selenium/ responde 200 y muestra el reporte de esa corrida.
