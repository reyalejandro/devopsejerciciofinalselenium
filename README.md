# Jenkins + SonarQube + Tomcat + Selenium: pipeline CI/CD de una app Java (código original, reproducido después)

[![CI](https://github.com/reyalejandro/jenkins-sonarqube-tomcat-selenium/actions/workflows/ci.yml/badge.svg)](https://github.com/reyalejandro/jenkins-sonarqube-tomcat-selenium/actions/workflows/ci.yml)
[![Pages](https://github.com/reyalejandro/jenkins-sonarqube-tomcat-selenium/actions/workflows/pages.yml/badge.svg)](https://reyalejandro.github.io/jenkins-sonarqube-tomcat-selenium/)

> **English summary.** Final project of a DevOps course at Tsoft: a declarative Jenkins pipeline checks out GitHub with stored credentials, opens a SonarQube environment, runs Maven compile, a unit-test stage (the repo has no unit tests, so it runs none) and WAR packaging, and deploys the WAR to Apache Tomcat 8 with the Deploy to container plugin. Selenium WebDriver UI tests (JUnit 4, Page Object, explicit waits, headless Chrome) target the deployed page. The original code is kept as delivered, except the Tomcat host, replaced by `tomcat.example.com`. Later, a Dockerfile, a Compose file and a GitHub Actions workflow were added: one command (`docker compose run --build --rm selenium`) builds the WAR with `mvn package`, deploys it to a Tomcat 9.0 container and runs the original Selenium tests in a container with Chromium; the CI also checks the page with curl. The tests exposed several bugs. The page is published after each successful CI run on main, with that run's report: **https://reyalejandro.github.io/jenkins-sonarqube-tomcat-selenium/**

## Qué resuelve

Muestra el camino completo de una app web Java desde el commit hasta el servidor: el pipeline baja el código, pasa por un control de calidad, compila, corre pruebas, empaqueta un WAR, lo despliega en Tomcat y define pruebas de interfaz contra la app desplegada. Es el ejercicio final del curso de DevOps de Tsoft.

Más tarde le agregué, en commits nuevos y sin tocar el código original, una reproducción ejecutable en GitHub Actions y una página pública que muestra el último reporte real.

## Flujo

```mermaid
flowchart LR
  subgraph J["Jenkins (original, jenkinsfile)"]
    A[GitHub] -->|credentialsId| B[Checkout]
    B --> C["Code Analysis<br/>withSonarQubeEnv"]
    C --> D["Compile<br/>mvn compile"]
    D --> E["Unit Test<br/>mvn test<br/>(sin pruebas)"]
    E --> F["Package<br/>WAR"]
    F --> G["Deploy<br/>Tomcat 8 /rps"]
    G --> H["Continuous Test<br/>(stage vacío)"]
  end
  subgraph GA["GitHub Actions (ci.yml)"]
    I["docker compose<br/>mvn package"] --> K["Tomcat 9.0<br/>:8081/rps"]
    K --> L["curl<br/>smoke test"]
    L --> M["Selenium original<br/>Chrome headless"]
    M --> N["report.json<br/>GitHub Pages"]
  end
```

## Paso a paso

Para reconstruir el proyecto desde cero, archivo por archivo, con los comandos y la salida esperada de cada paso: [docs/paso-a-paso.md](docs/paso-a-paso.md).

### Pipeline original de Jenkins

1. **Checkout** con una credencial guardada en Jenkins (`credentialsId: 'githubaccess'`), no un usuario y contraseña en el Jenkinsfile.
2. **Análisis:** el stage abre el entorno del servidor SonarQube con su token como credencial (`withSonarQubeEnv(credentialsId: 'token_sonar', ...)`).
3. **Compilación, stage de pruebas unitarias y empaquetado** con Maven (`mvn clean compile`, `mvn clean test`, `mvn clean package`): el resultado es un WAR. El repo no tiene `src/test`, así que `mvn test` no corre ninguna prueba unitaria: el stage existe pero está vacío de pruebas.
4. **Despliegue** en Tomcat 8 con el plugin *Deploy to container*, otra vez con una credencial de Jenkins (`tomcat-user`), en el contexto `/rps`.
5. **Pruebas de interfaz** con Selenium WebDriver y JUnit sobre la app ya desplegada ([`src/main/webapp/selenium`](src/main/webapp/selenium)):
   - `TestBase` levanta Chrome headless con WebDriverManager, que resuelve el driver.
   - `SeleniumBase` envuelve las acciones con **esperas explícitas** (`WebDriverWait`), sin pausas fijas.
   - `WTSPage` es el **Page Object** de la página; las pruebas validan el título, la fecha, el GIF, el texto del deploy y un clic.
   - El stage «Code Continuous Test» del Jenkinsfile quedó con `echo ''`: las pruebas no se ejecutaban desde el pipeline.

El host del Tomcat se reemplazó por `tomcat.example.com`. El repo se llamaba `devopsejerciciofinalselenium`, que es la URL que todavía figura en el checkout del `jenkinsfile`; GitHub redirige ese nombre viejo al actual.

### Reproducción en GitHub Actions

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) corre en cada push a `main`, en cada pull request y a mano (`workflow_dispatch`); si llega un commit nuevo a la misma rama, cancela la corrida anterior:

1. `docker compose build` arma las imágenes del [`Dockerfile`](Dockerfile): una etapa con Maven y JDK 8 corre `mvn package` (sin las fuentes de las pruebas, para que Tomcat no las sirva) y otra copia el WAR a `tomcat:9.0-jdk8-temurin` como `rps.war`. Tomcat 8.5, el más parecido al original, ya no tiene soporte. Las imágenes base están fijadas por digest, los paquetes de Debian (Chromium incluido) por una instantánea de snapshot.debian.org, y Tomcat corre con un usuario sin privilegios.
2. `docker compose up -d tomcat` levanta Tomcat en el puerto 8081 con el nombre de red `tomcat.example.com`, y el runner apunta ese nombre a 127.0.0.1: así las pruebas usan la misma URL que el código original (`http://tomcat.example.com:8081/rps/`).
3. **Smoke test con curl:** pide `/rps/` y verifica el título «Hola TSOFT!!» y el botón, que `/rps/selenium/base/TestBase.java` responda 404 y que Tomcat no corra como root. También guarda como evidencia el `Content-Type` y cómo llegan la «ó» y la fecha.
4. `docker compose run --build --rm selenium`, el mismo comando del inicio rápido, corre [`ci/selenium.sh`](ci/selenium.sh) en un contenedor con JDK 8, Maven, Python y Chromium con su ChromeDriver (paquetes de Debian). Maven no compila `src/main/webapp/selenium`, así que el script arma el classpath con `mvn dependency:build-classpath` y compila las pruebas con `javac`. Después corre [`ci/GifProbe.java`](ci/GifProbe.java) (evidencia para `test03`, ver abajo).
5. [`ci/run_selenium.py`](ci/run_selenium.py) corre cada clase con `org.junit.runner.JUnitCore` en Chromium headless, escribe `report.json` y **falla si algún resultado difiere del esperado**: compara el estado y, en las fallas esperadas, también el motivo (la excepción y el método de `WTSPage` donde corta), así una prueba que falle por otra causa no pasa por esperada. `actions/upload-artifact` guarda `report.json` como artefacto de la corrida.
6. [`.github/workflows/pages.yml`](.github/workflows/pages.yml) arranca cuando termina bien una corrida del CI por un push a `main` (`workflow_run`): baja el `report.json` de esa misma corrida con `actions/download-artifact` y publica [`site/index.html`](site/index.html) en GitHub Pages. Así la página, el badge del CI y el enlace a la corrida muestran siempre la misma corrida, y el CI no corre dos veces.

Resultado actual de las pruebas originales (está fijado en `ci/run_selenium.py`, con el motivo de cada falla):

| Prueba | Resultado | Motivo |
|---|---|---|
| `test01_ValidarTitulo` | pasa | |
| `test02_ValidarFecha` | falla | Espera que la fecha contenga un año fijo escrito en la prueba, y la JSP imprime la fecha actual del servidor |
| `test03_ValidarGIF` | falla | Tres bugs juntos (ver abajo): el `id` con typo, `getCssValue("url")` y el literal que el CI reemplaza |
| `test04_ValidarTextoDeploy` | falla | La JSP no declara `pageEncoding`: Tomcat responde `charset=ISO-8859-1` y la «ó» en UTF-8 llega como «Ã³» |
| `test05_ValidarClick` | pasa | Sólo comprueba que el botón exista y acepte el clic: el botón no hace nada y la prueba no verifica ningún resultado |

### Por qué `test03` no pasaría aunque se corrija el `id`

`WTSPage.validarGif()` hace `assertEquals("url('data:image/gif;base64,…')", findElmnt(divGIF).getCssValue("url"))`. Tiene tres problemas encadenados:

1. **El `id`:** la JSP empaquetada genera `<div id="conrgrats">` y el Page Object espera `//div[@id='congrats']`, así que la espera explícita corta con `TimeoutException`. Es el único error que muestra `report.json`, porque la prueba se detiene ahí.
2. **La propiedad CSS:** `url` no es una propiedad CSS; el GIF está en la regla `#congrats { background: … url('data:…') }`. `ci/GifProbe.java` corrige el `id` sólo en el navegador y muestra lo que leería la prueba. En el CI devuelve `getCssValue("url")` = `""` y `getCssValue("background-image")` = `url("data:image/gif;base64,…` (con comillas dobles, mientras que el literal esperado usa comillas simples). O sea, la aserción seguiría fallando.
3. **El literal en el CI:** para que `javac` compile, el CI reemplaza el literal de 97 KB por `"GIF literal removed in CI (over 65535 bytes)"`. Con ese reemplazo `test03` no puede pasar en el CI, se arregle lo que se arregle en la JSP.

El resultado de la sonda queda en `report.json` (`gif_probe`) y se ve en la página.

### El `index.jsp` de la raíz

Hay dos `index.jsp`. El que se empaqueta es [`src/main/webapp/index.jsp`](src/main/webapp/index.jsp): Maven arma el WAR desde `src/main/webapp` y el `Dockerfile` sólo copia `pom.xml` y `src`. El de la raíz es una copia anterior que subí junto con las pruebas: tiene el título «Hello World» (con ella `test01` fallaría) y es el único con el `id` bien escrito (`congrats`). Más tarde corregí la regla CSS en los dos archivos, pero el `div` del que sí se empaqueta quedó como `conrgrats`. No se usa en ningún build; lo dejo como parte del historial.

## Inicio rápido

Requiere Docker con Compose. Después de clonar:

```bash
docker compose run --build --rm selenium
```

Ese comando construye el WAR, levanta Tomcat (lo mismo que los stages «Code Package» y «Code Deploy»), corre las cinco pruebas Selenium en un contenedor con Chromium y deja los resultados en `report.json`. El CI corre exactamente ese comando. Tomcat queda levantado: abrí http://localhost:8081/rps/ y, al terminar, `docker compose down`.

El Jenkinsfile no se puede correr tal cual: depende de un Jenkins con las credenciales `githubaccess`, `token_sonar` y `tomcat-user`, un servidor SonarQube y un Tomcat 8 propios.

## Qué hace cada archivo

| Archivo | Origen | Qué hace |
|---|---|---|
| [`jenkinsfile`](jenkinsfile) | original | Pipeline declarativo de Jenkins: checkout, SonarQube, compilación, pruebas unitarias, empaquetado y deploy a Tomcat |
| [`pom.xml`](pom.xml) | original | Proyecto Maven: empaqueta el WAR (Java 1.8) y declara Selenium, JUnit, WebDriverManager y SLF4J |
| [`src/main/webapp/index.jsp`](src/main/webapp/index.jsp) y [`WEB-INF/web.xml`](src/main/webapp/WEB-INF/web.xml) | original | La app que se despliega y se prueba |
| [`index.jsp`](index.jsp) (raíz) | original | Copia vieja que no se empaqueta (ver arriba) |
| [`src/main/webapp/selenium/base`](src/main/webapp/selenium/base) | original | `TestBase` abre Chrome headless en la URL del Tomcat; `SeleniumBase` tiene las esperas explícitas |
| [`src/main/webapp/selenium/pages/WTSPage.java`](src/main/webapp/selenium/pages/WTSPage.java) | original | Page Object: localizadores y validaciones de la página |
| [`src/main/webapp/selenium/test`](src/main/webapp/selenium/test) | original | Las cinco pruebas JUnit |
| [`Dockerfile`](Dockerfile) | después | Build del WAR, imagen que corre las pruebas e imagen de Tomcat 9.0 con el WAR |
| [`compose.yaml`](compose.yaml) | después | Une Tomcat (`tomcat.example.com:8081`) y el contenedor de pruebas para correr todo con un comando |
| [`ci/selenium.sh`](ci/selenium.sh) | después | Espera a Tomcat, compila las pruebas con `javac` y corre la sonda y las pruebas |
| [`ci/run_selenium.py`](ci/run_selenium.py) | después | Corre cada prueba, compara estado y motivo con el esperado y escribe `report.json` |
| [`ci/GifProbe.java`](ci/GifProbe.java) | después | Sonda que muestra por qué `test03` no pasaría aunque se corrija el `id` |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | después | CI: build, deploy, smoke test y pruebas Selenium |
| [`.github/workflows/pages.yml`](.github/workflows/pages.yml) | después | Publica la página con el `report.json` de la corrida del CI |
| [`site/index.html`](site/index.html) | después | La página de GitHub Pages, en inglés |
| [`docs/paso-a-paso.md`](docs/paso-a-paso.md) | después | Guía para armar el proyecto de 0 a 100 |

## Herramientas y metodologías

### Herramientas

| Herramienta | Qué es | Qué hace en este proyecto | Para qué sirve |
|---|---|---|---|
| Jenkins | Servidor de automatización | Ejecuta el `jenkinsfile` declarativo de siete stages con la herramienta Maven llamada `maven` | Construir, probar y desplegar en cada cambio |
| Credenciales de Jenkins | Almacén de secretos de Jenkins | `githubaccess`, `token_sonar` y `tomcat-user` se usan por ID | Que contraseñas y tokens no queden en el código |
| Plugin Git de Jenkins | Paso `checkout` con `GitSCM` | Baja la rama `main` de GitHub | Traer el código al workspace |
| SonarQube (plugin SonarQube Scanner) | Servidor de análisis estático | El stage abre `withSonarQubeEnv`, pero corre `mvn clean test` sin `sonar:sonar`, así que no manda el análisis | Detectar bugs, code smells y vulnerabilidades antes de desplegar |
| Plugin Deploy to container | Plugin de Jenkins | Sube `**/*.war` a Tomcat 8 en el contexto `rps` | Desplegar un WAR sin copiarlo a mano |
| Maven | Herramienta de build de Java | Compila y empaqueta el WAR (`pom.xml`, Java 1.8), corre `mvn test` sin pruebas que ejecutar y arma el classpath de las pruebas Selenium | Builds repetibles con dependencias declaradas |
| Amazon Corretto y Eclipse Temurin (JDK 8), `javac` | Distribuciones de OpenJDK y el compilador de Java | Imágenes base `maven:3-amazoncorretto-8-debian` (build y pruebas) y `tomcat:9.0-jdk8-temurin` (runtime); `javac` compila las pruebas Selenium y `GifProbe` | Compilar y ejecutar Java 8 con JDKs libres y fijados |
| Java 8 y JSP | Lenguaje y páginas Java del lado del servidor | `src/main/webapp/index.jsp` muestra un título, un texto, la fecha del servidor, un botón y un GIF en CSS; el `index.jsp` de la raíz es una copia vieja que no se empaqueta | La app que se prueba |
| Apache Tomcat | Contenedor de servlets Java | Tomcat 8 en el código original; hoy un contenedor `tomcat:9.0-jdk8-temurin` en el puerto 8081 y sin root | Ejecutar apps web Java empaquetadas como WAR |
| Selenium WebDriver 3.141.59 | Librería de automatización de navegadores | Abre la página desplegada y valida título, fecha, GIF, texto y clic | Pruebas de interfaz de punta a punta |
| JUnit 4.13.2 | Framework de pruebas de Java | Estructura las pruebas (`@Before`, `@After`, `@Test`) y las corre con `JUnitCore` | Organizar y reportar pruebas |
| WebDriverManager 4.4.3 | Gestor de drivers para Selenium | Exporta la ruta de ChromeDriver; en el contenedor de pruebas se le carga en caché el ChromeDriver de Debian | No instalar drivers a mano |
| Chromium headless y ChromeDriver | Navegador sin ventana y su driver | Paquetes de Debian en el contenedor de pruebas; ejecutan las pruebas sin pantalla | Correr pruebas de UI en CI |
| SLF4J | Fachada de logging de Java | Muestra los mensajes de WebDriverManager | Logs legibles |
| Cucumber (sólo la propiedad `cucumber.version`) | Framework BDD | Está declarada en el `pom.xml` pero no hay dependencia ni features | Nada en este repo; quedó de una plantilla |
| Git y GitHub | Control de versiones y hosting | Historial desde el primer commit y origen del checkout de Jenkins | Trazabilidad de cada cambio |
| Docker | Contenedores | `Dockerfile` multi-stage: build con Maven, imagen que corre las pruebas e imagen de Tomcat con el WAR | El mismo entorno en cualquier máquina |
| Docker Compose | Levanta varios contenedores juntos | `compose.yaml` levanta Tomcat como `tomcat.example.com` y el contenedor de pruebas al lado | Correr la app y las pruebas con un comando |
| GitHub Actions | CI de GitHub | `ci.yml` construye, despliega, hace smoke test y corre Selenium; `pages.yml` publica la página después de cada corrida exitosa en `main` | Verificar el proyecto en cada push a `main` y en cada pull request |
| Artefactos de GitHub Actions (`actions/upload-artifact`, `actions/download-artifact`) | Almacenamiento de archivos de una corrida | `ci.yml` sube `report.json` y `pages.yml` lo baja de esa misma corrida dentro de `site/` | Pasar resultados entre jobs y workflows |
| curl | Cliente HTTP de línea de comandos | Comprueba que `/rps/` responda con el contenido esperado | Smoke test rápido después del deploy |
| Python | Lenguaje de scripting | `ci/run_selenium.py` corre cada prueba y escribe `report.json` | Convertir la salida de las pruebas en datos |
| Bash y utilidades de shell (`sed`, `grep`, `od`, `awk`, `find`) | Intérprete y herramientas de texto de Unix | `ci/selenium.sh` reemplaza el literal con `sed`, busca los `.java` con `find` y lee la versión de ChromeDriver con `awk`; el smoke test usa `grep` y `od -c` para mostrar los bytes de la «ó» | Automatizar pasos y dejar evidencia en el log |
| `GifProbe` (Selenium) | Programa Java de diagnóstico | Corrige el `id` sólo en el navegador y lee `getCssValue("url")` y `background-image` | Probar por qué `test03` falla, sin tocar el código original |
| GitHub Pages | Hosting estático de GitHub | Publica `site/index.html` con el último `report.json` | Documentación pública y gratuita |
| Mermaid | Diagramas como texto | Diagrama de flujo de este README | Diagramas versionados junto al código |

### Metodologías y prácticas

| Metodología o práctica | Cómo se aplica en el repo |
|---|---|
| CI/CD y pipeline as code | Todo el flujo está versionado: `jenkinsfile` (original) y `.github/workflows` (agregado después) |
| Page Object Model | `WTSPage` guarda los localizadores y las acciones; las pruebas sólo llaman a sus métodos |
| Esperas explícitas | `SeleniumBase` espera presencia o clickeabilidad con `WebDriverWait` en vez de pausas fijas |
| Shift-left de calidad | SonarQube está antes de compilar y desplegar (aunque no mandaba el análisis; ver abajo) |
| Smoke test y pruebas post-deploy | curl y Selenium verifican la app desplegada, no sólo el código |
| Gestión de secretos | Jenkins usa credenciales por ID; el CI actual no usa ningún secreto |
| Pruebas de caracterización | El CI fija el resultado actual de cada prueba original: si algo cambia, el build falla |
| Contenedores y artefacto inmutable | El WAR se construye una vez dentro de la imagen y se despliega esa misma imagen |
| Endurecimiento de la cadena de suministro y mínimo privilegio | Actions fijadas por SHA, imágenes base por digest y paquetes de Debian por una instantánea de snapshot.debian.org; `contents: read` y `pages: write` sólo en el job de deploy; Tomcat sin root |

No se usaron Scrum ni Kanban: fue un trabajo individual de curso, sin tablero ni sprints registrados en el repo.

## Qué salió mal y cómo lo resolví

- **Las pruebas Selenium nunca compilaban.** `WTSPage.java` tiene el GIF esperado como un literal de unos 97 KB y `javac` corta con «constant string too long» (el límite de una constante es 65.535 bytes). Cuando entregué el ejercicio no lo vi porque Maven no compila `src/main/webapp`. El CI compila una copia donde sólo se reemplaza ese literal; el código del repo queda igual.
- **WebDriverManager 4.4.3 no conoce las versiones actuales de ChromeDriver** (Google cambió el sitio de descarga a partir de la versión 115). En el contenedor de pruebas copio el ChromeDriver instalado a la caché de WebDriverManager y fijo esa versión con `-Dwdm.chromeDriverVersion`.
- **`javac` no encontraba la carpeta de salida.** Con JDK 8, `javac -d selenium-classes` no crea la carpeta; `ci/selenium.sh` la crea con `mkdir` antes de compilar.
- **Tres pruebas fallan por bugs reales del código original:** el año fijo escrito en la prueba de la fecha, el GIF de `test03` y la codificación de la JSP (ver la tabla de arriba). Las dejé como están y el CI las marca como fallas esperadas, con el motivo. En `test03` al principio vi sólo el typo del `id` (`conrgrats`): la espera corta en ese primer error y oculta los otros dos (`getCssValue("url")` y el literal reemplazado en el CI); agregué `GifProbe` para comprobarlo en el navegador.
- **La página podía quedar atrasada o mostrar otra corrida:** primero `pages.yml` sólo corría si cambiaba `site/**`; después volvía a correr el CI por su cuenta, así que el badge y la página podían mostrar corridas distintas. Ahora publica el `report.json` de la corrida del CI que acaba de terminar.
- **Las pruebas viajaban dentro del WAR:** al estar en `src/main/webapp`, los `.java` se empaquetaban y Tomcat los servía como archivos estáticos. El `Dockerfile` los saca antes de `mvn package` y el CI comprueba que respondan 404.
- **Maven Central respondió 429** (demasiadas peticiones) en una corrida; la relancé y pasó.

## Qué mejoraría

1. **SonarQube de verdad:** correr `sonar:sonar` y cortar el pipeline si no pasa el quality gate:
   ```groovy
   stage('Code Analysis') {
     steps { withSonarQubeEnv('sonar_scanner') { sh 'mvn -B clean verify sonar:sonar' } }
   }
   stage('Quality Gate') {
     steps { timeout(time: 5, unit: 'MINUTES') { waitForQualityGate abortPipeline: true } }
   }
   ```
2. **Mover las pruebas Selenium a `src/test/java`** (o a un módulo aparte), cargar la URL del entorno como parámetro y ejecutarlas en el stage «Code Continuous Test». Y que `test05` verifique algo: hoy sólo comprueba que el botón acepte el clic, porque el botón no hace nada.
3. **Arreglar los bugs de las pruebas y de la JSP:** comparar la fecha con el año actual; para `test03`, corregir el `id`, leer `getCssValue("background-image")` en lugar de `"url"` y comparar sólo el prefijo `url("data:image/gif;base64,` o un hash del GIF en vez de un literal de 97 KB (que además permitiría compilar sin reemplazos); y declarar `<%@ page pageEncoding="UTF-8" %>`.
4. **Agregar pruebas unitarias reales** en `src/test/java` para que el stage «Code Unit Test» pruebe algo, y borrar el `index.jsp` de la raíz.
5. **Deploy por HTTPS y Manager restringido:** el plugin sube el WAR al Tomcat Manager con usuario y contraseña en autenticación Basic sobre HTTP plano (`http://tomcat.example.com:8081`), así que viajan sin cifrar. Pasaría a HTTPS y limitaría el Manager a la IP de Jenkins con una `RemoteAddrValve`.
6. **Un solo build:** `mvn verify` una vez en lugar de `clean` en cada stage.
7. **Versiones actuales:** Selenium 4 (que ya trae Selenium Manager) y JUnit 5.
