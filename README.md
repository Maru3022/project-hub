<div align="center">

# 🏋️ FitFlow

### Микросервисная фитнес-платформа на Java / Spring

**Восемь сервисов · Event-driven интеграция · Saga · Observability · DevSecOps**

[![Java](https://img.shields.io/badge/Java-17%20%2F%2021-orange?logo=openjdk)](https://openjdk.org/)
[![Spring Boot](https://img.shields.io/badge/Spring%20Boot-4.x-brightgreen?logo=springboot)](https://spring.io/projects/spring-boot)
[![Kafka](https://img.shields.io/badge/Apache%20Kafka-event%20driven-231F20?logo=apachekafka)](https://kafka.apache.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-persistence-4169E1?logo=postgresql)](https://www.postgresql.org/)
[![Redis](https://img.shields.io/badge/Redis-cache%20%2F%20state-DC382D?logo=redis)](https://redis.io/)
[![Elasticsearch](https://img.shields.io/badge/Elasticsearch-search-005571?logo=elasticsearch)](https://www.elastic.co/elasticsearch)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)](https://www.docker.com/)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-Kustomize-326CE5?logo=kubernetes)](https://kubernetes.io/)
[![Documentation CI](https://github.com/Maru3022/project-hub/actions/workflows/ci.yml/badge.svg?branch=docs%2Fverified-fitflow-status)](https://github.com/Maru3022/project-hub/actions/workflows/ci.yml)

[Локальный runtime](https://github.com/Maru3022/fitflow-local) · [Проверки GitHub Actions](https://github.com/Maru3022/project-hub/actions) · [Документационный PR](https://github.com/Maru3022/project-hub/pull/3)

</div>

---

## Навигация

- [О проекте](#-о-проекте)
- [Архитектура](#-архитектура)
- [Карта сервисов](#-карта-сервисов)
- [Saga и событийная интеграция](#-saga-и-событийная-интеграция)
- [Проверки и доказательства](#-проверки-и-доказательства)
- [Запуск](#-локальный-запуск)
- [Границы готовности](#-границы-готовности)

## 🎯 О проекте

FitFlow — портфолио-проект распределённой системы, предназначенный для демонстрации backend-инженерии: разделения доменов, асинхронного взаимодействия, согласованности данных, отказоустойчивости, наблюдаемости и автоматизированных проверок.

Это **не заявление о завершённой публичной production-системе**. Репозитории развиваются независимо, а интеграционная конфигурация фиксирует версии и коммиты компонентов, которые используются в runtime-проверках.

## 🧭 Архитектура

~~~mermaid
flowchart TB
    User[Web client] --> Nginx[Frontend / Nginx]
    Nginx --> Gateway[API Gateway]
    Gateway --> Eureka[Eureka registry]
    Gateway --> Training[Training Service]
    Gateway --> Trains[Trains Service]
    Gateway --> Nutrition[Nutrition Service]
    Gateway --> Notification[Notification Service]
    Gateway --> Recommendation[Recommendation Service]
    Gateway --> Saga[Saga Orchestrator]
    Training --> Kafka[(Kafka)]
    Trains --> Kafka
    Nutrition --> Kafka
    Notification --> Kafka
    Saga <--> Kafka
    Training --> PG[(PostgreSQL)]
    Trains --> PG
    Nutrition --> PG
    Notification --> PG
    Recommendation --> ES[(Elasticsearch)]
    Gateway --> Redis[(Redis)]
    Recommendation --> Redis
    Eureka -. discovery .- Gateway
    Eureka -. discovery .- Training
    Eureka -. discovery .- Trains
~~~

Каждый сервис имеет собственную ответственность, конфигурацию и проверки. PostgreSQL хранит транзакционные данные, Kafka связывает событиями независимые компоненты, Redis используется для кэша/состояния, Elasticsearch — для поисковых сценариев.

## 🧩 Карта сервисов

| Компонент | Репозиторий | Ответственность |
|---|---|---|
| 🌐 API Gateway | [API_Gateway](https://github.com/Maru3022/API_Gateway) | Edge routing, JWT, rate limiting, circuit breakers |
| 🧭 Eureka Server | [Eureka-server](https://github.com/Maru3022/Eureka-server) | Service discovery и peer registry |
| 🔁 Saga Orchestrator | [Saga-Orchestrator](https://github.com/Maru3022/Saga-Orchestrator) | Оркестрация бизнес-процессов, retries и компенсации |
| 🏋️ Training Service | [Training-Servive](https://github.com/Maru3022/Training-Servive) | Тренировки, упражнения и кабинеты |
| 🏃 Trains Service | [Trains-Service](https://github.com/Maru3022/Trains-Service) | Прогресс, подходы и расчёт 1RM |
| 🥗 Nutrition Service | [Training-Nutrition](https://github.com/Maru3022/Training-Nutrition) | Дневник питания, КБЖУ и советы |
| 🔔 Notification Service | [Training_Notification](https://github.com/Maru3022/Training_Notification) | Уведомления по событиям |
| 🤖 Recommendation Service | [Recommendation-Service](https://github.com/Maru3022/Recommendation-Service) | Лента, социальный граф и поиск |

## 🔁 Saga и событийная интеграция

Один из сквозных сценариев — создание связанных пользовательских ресурсов. Оркестратор запускает шаги через Kafka, получает ответы, повторяет временно неуспешные операции и инициирует компенсации при окончательном отказе.

~~~mermaid
sequenceDiagram
    participant O as Saga Orchestrator
    participant N as Notification
    participant T as Trains
    participant F as Nutrition
    O->>N: Send notification
    N-->>O: Result
    O->>T: Create cabinet
    T-->>O: Result
    O->>F: Calculate nutrition
    F-->>O: Result
    alt All steps successful
        O->>O: Mark completed
    else A step failed
        O->>T: Compensate cabinet
        O->>N: Compensate notification
        O->>O: Mark compensated / failed
    end
~~~

В сервисах используются Outbox/idempotency-подходы, но детали реализации и уровень гарантий различаются. Для каждого участника нужно смотреть его README и тесты.

## ✅ Проверки и доказательства

Статусы CI относятся к конкретным коммитам и веткам. Старые красные запуски в истории GitHub не обязательно означают, что текущая версия падает.

Последние проверенные интеграционные точки:

- [FitFlow isolated CI / Eureka E2E — run #51410480785](https://github.com/Maru3022/fitflow-local/actions/runs/51410480785).
- [FitFlow Security — run #51410480790](https://github.com/Maru3022/fitflow-local/actions/runs/51410480790).
- [Full Compose smoke — run #51400627182](https://github.com/Maru3022/fitflow-local/actions/runs/51400627182).
- [Документационный CI — run #51406622185](https://github.com/Maru3022/project-hub/actions/runs/51406622185).

Эти проверки подтверждают конкретные сборки и интеграционные сценарии. Они **не доказывают**, что каждый возможный пользовательский workflow всех восьми сервисов прошёл полный end-to-end тест.

## 🚀 Локальный запуск

Для интеграционного окружения используется отдельный репозиторий:

**[Maru3022/fitflow-local](https://github.com/Maru3022/fitflow-local)**

В нём находятся Compose-конфигурация, локальные настройки окружения, стартовые и smoke-test скрипты, а также runtime manifest с закреплёнными версиями и коммитами сервисов.

~~~powershell
# Из клонированного fitflow-local на Windows
.\start.ps1

# После успешного старта — интеграционный smoke test
.\smoke-test.ps1

# Остановить контейнеры
.\stop.ps1
~~~

См. README локального runtime: **[fitflow-local](https://github.com/Maru3022/fitflow-local)**.

## 🧱 Границы готовности

| Область | Что можно утверждать |
|---|---|
| Сборка и CI | Проверяются отдельными GitHub Actions workflow |
| Eureka + Gateway | Есть изолированные runtime E2E сценарии регистрации, маршрутизации и восстановления |
| Compose | Есть smoke-проверка полного локального стека |
| Security | Есть Gitleaks/Trivy и другие security workflow в отдельных репозиториях |
| Kubernetes | Манифесты и overlays хранятся в сервисных репозиториях; запуск зависит от кластера и secrets |
| Public production deployment | Не заявляется: публичный домен, TLS, внешняя инфраструктура и эксплуатационный процесс не являются подтверждённым результатом этого проекта |

## 📚 Документация по компонентам

Начните с нужного сервиса из [карты сервисов](#-карта-сервисов), затем откройте его README, API docs и Kubernetes guide. Центральный репозиторий служит навигацией и архитектурной картой, а не заменяет документацию отдельных приложений.

---

<div align="center">

**FitFlow — engineering portfolio project**

Архитектура · Backend · Messaging · Reliability · Observability · DevSecOps

</div>
