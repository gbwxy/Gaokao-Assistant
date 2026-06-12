FROM gradle:8.14-jdk21 AS build
WORKDIR /workspace
COPY settings.gradle gradlew gradlew.bat ./
COPY gradle ./gradle
COPY app ./app
RUN ./gradlew :app:bootJar --no-daemon

FROM eclipse-temurin:21-jre
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*
COPY --from=build /workspace/app/build/libs/*.jar /app/gaokao-assistant.jar
EXPOSE 8000
ENTRYPOINT ["java", "-jar", "/app/gaokao-assistant.jar"]
