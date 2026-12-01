# Jenkins + SonarQube + Tomcat + Selenium: pipeline CI/CD de una app Java (2022, reproducido en 2026)

[![CI](https://github.com/reyalejandro/jenkins-sonarqube-tomcat-selenium/actions/workflows/ci.yml/badge.svg)](https://github.com/reyalejandro/jenkins-sonarqube-tomcat-selenium/actions/workflows/ci.yml)
[![Pages](https://github.com/reyalejandro/jenkins-sonarqube-tomcat-selenium/actions/workflows/pages.yml/badge.svg)](https://reyalejandro.github.io/jenkins-sonarqube-tomcat-selenium/)

> **English summary.** Final project of a DevOps course at Tsoft (Feb–Apr 2022): a declarative Jenkins pipeline checks out GitHub with stored credentials, opens a SonarQube environment, runs Maven compile, unit tests and WAR packaging, and deploys the WAR to Apache Tomcat 8 with the Deploy to container plugin. Selenium WebDriver UI tests (JUnit 4, Page Object, explicit waits, headless Chrome) target the deployed page. The 2022 code is kept as delivered. In December 2026 a Dockerfile and a GitHub Actions workflow were added: they build the WAR with `mvn package`, deploy it to a Tomcat 8.5 container, check it with curl and run the original Selenium tests, which exposed four bugs in them. Live page with the latest real CI report: **https://reyalejandro.github.io/jenkins-sonarqube-tomcat-selenium/**

## Qué resuelve

Muestra el camino completo de una app web Java desde el commit hasta el servidor: el pipeline baja el código, pasa por un control de calidad, compila, corre pruebas, empaqueta un WAR, lo despliega en Tomcat y define pruebas de interfaz contra la app desplegada. Es el ejercicio final del curso de DevOps de Tsoft (febrero a abril de 2022).

En diciembre de 2026 le agregué, en commits nuevos y sin tocar el código de 2022, una reproducción ejecutable en GitHub Actions y una página pública que muestra el último reporte real.

## Flujo

```mermaid
flowchart LR
  subgraph J["Jenkins (2022, jenkinsfile)"]
    A[GitHub] -->|credentialsId| B[Checkout]
    B --> C["Code Analysis<br/>withSonarQubeEnv"]
    C --> D["Compile<br/>mvn compile"]
    D --> E["Unit Test<br/>mvn test"]
    E --> F["Package<br/>WAR"]
    F --> G["Deploy<br/>Tomcat 8 /rps"]
    G --> H["Continuous Test<br/>(stage vacío)"]
  end
  subgraph GA["GitHub Actions (2026, ci.yml)"]
    I["docker build<br/>mvn package"] --> K["Tomcat 8.5<br/>:8081/rps"]
    K --> L["curl<br/>smoke test"]
    L --> M["Selenium 2022<br/>Chrome headless"]
    M --> N["report.json<br/>GitHub Pages"]
  end
```

## Paso a paso

### Pipeline original de Jenkins (2022)

1. **Checkout** con una credencial guardada en Jenkins (`credentialsId: 'githubaccess'`), no un usuario y contraseña en el Jenkinsfile.
2. **Análisis:** el stage abre el entorno del servidor SonarQube con su token como credencial (`withSonarQubeEnv(credentialsId: 'token_sonar', ...)`).
3. **Compilación, pruebas unitarias y empaquetado** con Maven (`mvn clean compile`, `mvn clean test`, `mvn clean package`): el resultado es un WAR.
4. **Despliegue** en Tomcat 8 con el plugin *Deploy to container*, otra vez con una credencial de Jenkins (`tomcat-user`), en el contexto `/rps`.
5. **Pruebas de interfaz** con Selenium WebDriver y JUnit sobre la app ya desplegada ([`src/main/webapp/selenium`](src/main/webapp/selenium)):
   - `TestBase` levanta Chrome headless con WebDriverManager, que resuelve el driver.
   - `SeleniumBase` envuelve las acciones con **esperas explícitas** (`WebDriverWait`), sin pausas fijas.
   - `WTSPage` es el **Page Object** de la página; las pruebas validan el título, la fecha, el GIF, el texto del deploy y un clic.
   - El stage «Code Continuous Test» del Jenkinsfile quedó con `echo ''`: las pruebas no se ejecutaban desde el pipeline.

El host del Tomcat se reemplazó por `tomcat.example.com`.

### Reproducción en GitHub Actions (2026)

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) corre en cada push y pull request:

1. `docker build` usa el [`Dockerfile`](Dockerfile): una etapa con Maven y JDK 8 corre `mvn package` y otra copia el WAR a `tomcat:8.5-jdk8-temurin` como `rps.war`.
2. Levanta el contenedor en el puerto 8081 y apunta `tomcat.example.com` a 127.0.0.1, así las pruebas usan la misma URL que en 2022 (`http://tomcat.example.com:8081/rps/`).
3. **Smoke test con curl:** pide `/rps/` y verifica el título «Hola TSOFT!!» y el botón. También guarda como evidencia el `Content-Type` y cómo llegan la «ó» y la fecha.
4. Maven no compila `src/main/webapp/selenium`, así que el CI arma el classpath con `mvn dependency:build-classpath` y compila las pruebas con `javac`.
5. [`ci/run_selenium.py`](ci/run_selenium.py) corre cada clase con `org.junit.runner.JUnitCore` en Chrome headless, escribe `report.json` y **falla si algún resultado difiere del esperado**.
6. [`.github/workflows/pages.yml`](.github/workflows/pages.yml) reutiliza ese CI, descarga `report.json` y publica [`site/index.html`](site/index.html) en GitHub Pages.

Resultado actual de las pruebas de 2022 (está fijado en `ci/run_selenium.py`):

| Prueba | Resultado | Motivo |
|---|---|---|
| `test01_ValidarTitulo` | pasa | |
| `test02_ValidarFecha` | falla | Espera que la fecha contenga «2022», y la JSP imprime la fecha actual del servidor |
| `test03_ValidarGIF` | falla | El Page Object busca `#congrats` y la JSP genera `id="conrgrats"` |
| `test04_ValidarTextoDeploy` | falla | La JSP no declara `pageEncoding`: Tomcat responde `charset=ISO-8859-1` y la «ó» en UTF-8 llega como «Ã³» |
| `test05_ValidarClick` | pasa | |

## Inicio rápido

Requiere Docker. Después de clonar:

```bash
docker build -t rps . && docker run --rm -p 8081:8080 rps
```

Abrí http://localhost:8081/rps/. Ese comando hace lo mismo que los stages «Code Package» y «Code Deploy».

Para correr también las pruebas Selenium en tu máquina (Java, Maven y Chrome instalados, y una línea `127.0.0.1 tomcat.example.com` en el archivo hosts), seguí los pasos 4 y 5 de `ci.yml`. El Jenkinsfile no se puede correr tal cual: depende de un Jenkins con las credenciales `githubaccess`, `token_sonar` y `tomcat-user`, un servidor SonarQube y un Tomcat 8 propios.

## Herramientas y metodologías

### Herramientas

| Herramienta | Qué es | Qué hace en este proyecto | Para qué sirve |
|---|---|---|---|
| Jenkins | Servidor de automatización | Ejecuta el `jenkinsfile` declarativo de siete stages con la herramienta Maven llamada `maven` | Construir, probar y desplegar en cada cambio |
| Credenciales de Jenkins | Almacén de secretos de Jenkins | `githubaccess`, `token_sonar` y `tomcat-user` se usan por ID | Que contraseñas y tokens no queden en el código |
| Plugin Git de Jenkins | Paso `checkout` con `GitSCM` | Baja la rama `main` de GitHub | Traer el código al workspace |
| SonarQube (plugin SonarQube Scanner) | Servidor de análisis estático | El stage abre `withSonarQubeEnv`, pero corre `mvn clean test` sin `sonar:sonar`, así que no manda el análisis | Detectar bugs, code smells y vulnerabilidades antes de desplegar |
| Plugin Deploy to container | Plugin de Jenkins | Sube `**/*.war` a Tomcat 8 en el contexto `rps` | Desplegar un WAR sin copiarlo a mano |
| Maven | Herramienta de build de Java | Compila, prueba y empaqueta el WAR (`pom.xml`, Java 1.8) y arma el classpath de las pruebas | Builds repetibles con dependencias declaradas |
| Java 8 y JSP | Lenguaje y páginas Java del lado del servidor | `index.jsp` muestra un título, un texto, la fecha del servidor y un botón | La app que se prueba |
| Apache Tomcat | Contenedor de servlets Java | Tomcat 8 en 2022; contenedor `tomcat:8.5-jdk8-temurin` en el CI | Ejecutar apps web Java empaquetadas como WAR |
| Selenium WebDriver 3.141.59 | Librería de automatización de navegadores | Abre la página desplegada y valida título, fecha, GIF, texto y clic | Pruebas de interfaz de punta a punta |
| JUnit 4.13.2 | Framework de pruebas de Java | Estructura las pruebas (`@Before`, `@After`, `@Test`) y las corre con `JUnitCore` | Organizar y reportar pruebas |
| WebDriverManager 4.4.3 | Gestor de drivers para Selenium | Exporta la ruta de ChromeDriver; en el CI se le carga en caché el driver del runner | No instalar drivers a mano |
| Chrome headless y ChromeDriver | Navegador sin ventana y su driver | Ejecutan las pruebas en un servidor sin pantalla | Correr pruebas de UI en CI |
| SLF4J | Fachada de logging de Java | Muestra los mensajes de WebDriverManager | Logs legibles |
| Cucumber (sólo la propiedad `cucumber.version`) | Framework BDD | Está declarada en el `pom.xml` pero no hay dependencia ni features | Nada en este repo; quedó de una plantilla |
| Git y GitHub | Control de versiones y hosting | Historial desde 2022 y origen del checkout de Jenkins | Trazabilidad de cada cambio |
| Docker | Contenedores | `Dockerfile` multi-stage: build con Maven y luego imagen de Tomcat con el WAR | Correr la app con un comando en cualquier máquina |
| GitHub Actions | CI de GitHub | `ci.yml` construye, despliega, hace smoke test y corre Selenium; `pages.yml` publica la página | Verificar el proyecto en cada push |
| curl | Cliente HTTP de línea de comandos | Comprueba que `/rps/` responda con el contenido esperado | Smoke test rápido después del deploy |
| Python | Lenguaje de scripting | `ci/run_selenium.py` corre cada prueba y escribe `report.json` | Convertir la salida de las pruebas en datos |
| GitHub Pages | Hosting estático de GitHub | Publica `site/index.html` con el último `report.json` | Documentación pública y gratuita |
| Mermaid | Diagramas como texto | Diagrama de flujo de este README | Diagramas versionados junto al código |

### Metodologías y prácticas

| Metodología o práctica | Cómo se aplica en el repo |
|---|---|
| CI/CD y pipeline as code | Todo el flujo está versionado: `jenkinsfile` (2022) y `.github/workflows` (2026) |
| Page Object Model | `WTSPage` guarda los localizadores y las acciones; las pruebas sólo llaman a sus métodos |
| Esperas explícitas | `SeleniumBase` espera presencia o clickeabilidad con `WebDriverWait` en vez de pausas fijas |
| Shift-left de calidad | SonarQube está antes de compilar y desplegar (aunque no mandaba el análisis; ver abajo) |
| Smoke test y pruebas post-deploy | curl y Selenium verifican la app desplegada, no sólo el código |
| Gestión de secretos | Jenkins usa credenciales por ID; el CI de 2026 no usa ningún secreto |
| Pruebas de caracterización | El CI fija el resultado actual de cada prueba de 2022: si algo cambia, el build falla |
| Contenedores y artefacto inmutable | El WAR se construye una vez dentro de la imagen y se despliega esa misma imagen |
| Endurecimiento de la cadena de suministro y mínimo privilegio | Actions fijadas por SHA; `contents: read` y `pages: write` sólo en el job de deploy |

No se usaron Scrum ni Kanban: fue un trabajo individual de curso, sin tablero ni sprints registrados en el repo.

## Qué salió mal y cómo lo resolví

- **Las pruebas Selenium nunca compilaban.** `WTSPage.java` tiene el GIF esperado como un literal de unos 97 KB y `javac` corta con «constant string too long» (el límite de una constante es 65.535 bytes). En 2022 no lo vi porque Maven no compila `src/main/webapp`. El CI compila una copia donde sólo se reemplaza ese literal; el código del repo queda igual.
- **WebDriverManager 4.4.3 no conoce las versiones actuales de ChromeDriver** (Google cambió el sitio de descarga a partir de la versión 115). En el CI copio el ChromeDriver del runner a la caché de WebDriverManager y fijo esa versión con `-Dwdm.chromeDriverVersion`.
- **Tres pruebas fallan por bugs reales de 2022:** la fecha fija «2022», el typo `conrgrats` y la codificación de la JSP (ver la tabla de arriba). Las dejé como están y el CI las marca como fallas esperadas, con el motivo.
- **Las pruebas viajan dentro del WAR:** al estar en `src/main/webapp`, los `.java` se empaquetan y Tomcat los sirve como archivos estáticos.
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
2. **Mover las pruebas Selenium a `src/test/java`** (o a un módulo aparte), cargar la URL del entorno como parámetro y ejecutarlas en el stage «Code Continuous Test».
3. **Arreglar los tres bugs:** comparar la fecha con el año actual, corregir el `id` y declarar `<%@ page pageEncoding="UTF-8" %>`.
4. **Un solo build:** `mvn verify` una vez en lugar de `clean` en cada stage.
5. **Versiones actuales:** Selenium 4 (que ya trae Selenium Manager), JUnit 5 y un Tomcat con soporte.
