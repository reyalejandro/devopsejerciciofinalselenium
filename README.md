# Pipeline Jenkins con SonarQube, Tomcat y pruebas Selenium

Ejercicio final de Tsoft (febrero a abril de 2022). Un pipeline de Jenkins baja el código de GitHub, lo analiza, lo compila, corre las pruebas unitarias, empaqueta un WAR y lo despliega en Tomcat. Sobre la app desplegada corren pruebas de interfaz con Selenium.

> **English summary.** Jenkins pipeline (Feb–Apr 2022): GitHub checkout with stored credentials, SonarQube environment, Maven compile, unit tests and WAR packaging, deployment to Apache Tomcat 8 with the Deploy to Container plugin, and Selenium WebDriver UI tests (JUnit, Page Object, headless Chrome) against the deployed app.

## Flujo

```mermaid
flowchart LR
  A[GitHub] -->|credentialsId| B[Checkout]
  B --> C["Code Analysis<br/>withSonarQubeEnv"]
  C --> D["Compile<br/>mvn compile"]
  D --> E["Unit Test<br/>mvn test"]
  E --> F["Package<br/>WAR"]
  F --> G["Deploy<br/>Tomcat 8 /rps"]
  G --> H["Selenium<br/>Chrome headless"]
  H -.valida.-> G
```

## Paso a paso

1. **Checkout** con una credencial guardada en Jenkins (`credentialsId: 'githubaccess'`), no un usuario y contraseña en el Jenkinsfile.
2. **Análisis:** el stage abre el entorno del servidor SonarQube con su token como credencial (`withSonarQubeEnv(credentialsId: 'token_sonar', ...)`).
3. **Compilación, pruebas unitarias y empaquetado** con Maven: el resultado es un WAR.
4. **Despliegue** en Tomcat 8 con el plugin *Deploy to container*, otra vez con una credencial de Jenkins (`tomcat-user`), en el contexto `/rps`.
5. **Pruebas de interfaz** con Selenium WebDriver y JUnit sobre la app ya desplegada ([`src/main/webapp/selenium`](src/main/webapp/selenium)):
   - `TestBase` levanta Chrome headless con WebDriverManager, que baja el driver correcto.
   - `SeleniumBase` envuelve las acciones con **esperas explícitas** (`WebDriverWait`), sin pausas fijas.
   - `WTSPage` es el **Page Object** de la página; las pruebas validan el título, la fecha, el GIF, el texto del deploy y un clic.

El host del Tomcat se reemplazó por `tomcat.example.com`.

## Qué conocimientos DevOps muestra

- **Pipeline declarativo** con un stage por responsabilidad.
- **Manejo de credenciales de Jenkins** para GitHub, SonarQube y Tomcat.
- **Calidad en el pipeline:** integración con SonarQube.
- **Despliegue automatizado** de un WAR en un servidor de aplicaciones Java.
- **Pruebas después del despliegue**, contra el entorno real, y no sólo pruebas unitarias.
- **Automatización de pruebas mantenible:** Page Object, esperas explícitas y navegador headless para correr en un servidor.

## Qué cambiaría hoy

Lo dejo como lo entregué en 2022. Con lo que sé hoy:

1. **SonarQube de verdad:** el stage abre el entorno de SonarQube pero corre `mvn clean test`, sin el goal `sonar:sonar`, así que no manda el análisis. Lo haría así y cortaría el pipeline si no pasa el quality gate:
   ```groovy
   stage('Code Analysis') {
     steps { withSonarQubeEnv('sonar_scanner') { sh 'mvn -B clean verify sonar:sonar' } }
   }
   stage('Quality Gate') {
     steps { timeout(time: 5, unit: 'MINUTES') { waitForQualityGate abortPipeline: true } }
   }
   ```
2. **Las pruebas de Selenium** van en `src/test/java`, no dentro de `webapp`, y se ejecutan en el stage «Code Continuous Test», que hoy está vacío, con la URL del entorno como parámetro.
3. **Un solo build:** compilar y empaquetar una vez (`mvn verify`) en vez de `clean` en cada stage.
4. **Versiones:** Selenium 4 y JUnit 5.
