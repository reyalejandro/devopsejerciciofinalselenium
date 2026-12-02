# Reproduce los stages "Code Package" y "Code Deploy" del Jenkinsfile de 2022:
# mvn package del WAR y despliegue en Tomcat bajo el contexto /rps.
# Imágenes fijadas por digest (tag de referencia al lado). Tomcat 8.5 dejó de tener soporte
# en marzo de 2024; se usa Tomcat 9.0, que sigue soportando Java 8 y javax.servlet.
FROM maven:3-amazoncorretto-8-debian@sha256:1b7e0497fb00726dc71980ec9ea0715f4160c73237d0a0feb9d473e65c04cbe1 AS build
WORKDIR /app
COPY pom.xml .
COPY src ./src
# Reintentos: Maven Central a veces responde 429 o 503.
# Las pruebas de 2022 están en src/main/webapp/selenium: se sacan para que Tomcat no sirva sus .java.
RUN rm -rf src/main/webapp/selenium && mvn -B -q -Daether.connector.http.retryHandler.count=6 -Daether.connector.http.retryHandler.interval=10000 package

# Imagen que corre las pruebas Selenium (docker compose run selenium): JDK 8, Maven,
# Python y Chromium con su ChromeDriver, de los repositorios firmados de Debian.
FROM maven:3-amazoncorretto-8-debian@sha256:1b7e0497fb00726dc71980ec9ea0715f4160c73237d0a0feb9d473e65c04cbe1 AS selenium
RUN apt-get update \
 && apt-get install -y --no-install-recommends chromium chromium-driver python3 curl \
 && rm -rf /var/lib/apt/lists/* \
 && echo 'export CHROMIUM_FLAGS="$CHROMIUM_FLAGS --no-sandbox --disable-dev-shm-usage"' > /etc/chromium.d/container
WORKDIR /work
CMD ["bash", "ci/selenium.sh"]

FROM tomcat:9.0-jdk8-temurin@sha256:e2505bb4bba2e54db6d554ebb3a298a454b9eef3f98609ff2cf8262aa1ab4dae
# Puerto 8081, el de la URL de las pruebas de 2022; usuario sin privilegios.
RUN sed -i 's/port="8080"/port="8081"/' conf/server.xml \
 && useradd -r tomcat \
 && mkdir -p conf/Catalina/localhost \
 && chown -R tomcat logs temp work webapps conf/Catalina
COPY --from=build /app/target/*.war webapps/rps.war
USER tomcat
EXPOSE 8081
