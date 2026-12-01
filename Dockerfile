# Reproduce los stages "Code Package" y "Code Deploy" del Jenkinsfile de 2022:
# mvn package del WAR y despliegue en Tomcat 8.5 bajo el contexto /rps.
FROM maven:3.9-eclipse-temurin-8 AS build
WORKDIR /app
COPY pom.xml .
COPY src ./src
RUN mvn -B -q package

FROM tomcat:8.5-jdk8-temurin
COPY --from=build /app/target/*.war /usr/local/tomcat/webapps/rps.war
EXPOSE 8080
