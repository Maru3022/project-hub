<div align="center">

# 🏋️ FitFlow — Микросервисная фитнес-платформа

### Production-grade distributed system на Java/Spring, спроектированная как если бы за ней стояла нагрузка, SLA и команда

[![Java](https://img.shields.io/badge/Java-17%20%2F%2021-orange?logo=openjdk)](.)
[![Spring Boot](https://img.shields.io/badge/Spring%20Boot-3.x-brightgreen?logo=spring)](.)
[![Spring Cloud](https://img.shields.io/badge/Spring%20Cloud-Gateway%20%2F%20Eureka-6DB33F)](.)
[![Kafka](https://img.shields.io/badge/Apache%20Kafka-Event--Driven-231F20?logo=apachekafka)](.)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Flyway-336791?logo=postgresql)](.)
[![Redis](https://img.shields.io/badge/Redis-Cache-DC382D?logo=redis)](.)
[![Elasticsearch](https://img.shields.io/badge/Elasticsearch-Search%20%2F%20kNN-005571?logo=elasticsearch)](.)
[![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker)](.)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-HPA%20%2F%20Kustomize-326CE5?logo=kubernetes)](.)
[![CI/CD](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF?logo=githubactions)](.)
[![Security](https://img.shields.io/badge/Security-Trivy%20%2F%20CodeQL%20%2F%20OWASP-red?logo=snyk)](.)

**8 независимых сервисов · 283 Java-классов · 68 тест-файлов · 8 CI/CD-пайплайнов**

</div>

---

## TL;DR для рекрутера / тех. лида

Это не CRUD-туториал «на одну вечеринку». Это распределённая система из **8 микросервисов**, где есть:

- **оркестрируемый Saga-паттерн** с компенсациями и Outbox для согласованности данных без распределённых транзакций;
- **Event-Driven архитектура** на Kafka вместо синхронных вызовов между сервисами;
- **AI/RAG-поиск** на векторных embeddings (OpenAI + Elasticsearch kNN) внутри Recommendation Service;
- **полноценный DevSecOps**: Trivy, OWASP Dependency-Check, CodeQL, SBOM (CycloneDX), Checkstyle, mutation-тестирование (PIT) — в 8 отдельных GitHub Actions пайплайнах;
- **observability из коробки**: Prometheus, Grafana, Loki, distributed tracing (Zipkin/Brave), structured logging с correlation-id;
- **Kubernetes-ready** манифесты: HPA, PodDisruptionBudget, NetworkPolicy, Kustomize-оверлеи (dev/staging/prod), HA-кластер Eureka из двух peer-нод.

Каждый сервис — отдельный git-репозиторий, отдельный CI/CD, отдельная база. Этот репозиторий — точка входа: архитектурная карта системы и витрина инженерных решений.

---

## 🗺 Архитектура системы

```
                                   ┌────────────────────┐
                                   │   Клиент / Frontend │
                                   └──────────┬──────────┘
                                              │
                                              ▼
                                   ┌────────────────────┐
                                   │     API Gateway      │
                                   │ Spring Cloud Gateway  │
                                   │  JWT · Resilience4j   │
                                   └──────────┬──────────┘
                                              │
                              discovery ┌─────┴─────┐
                              ┌─────────┤  Eureka    ├─────────┐
                              │         │ (peer1/2)  │         │
                              │         └────────────┘         │
                              ▼                                ▼
        ┌─────────────────────────────────────┐   ┌───────────────────────┐
        │            Бизнес-сервисы             │   │   Saga Orchestrator    │
        │                                        │   │ compensating tx, retry │
        │  • Training Service  (CRUD тренировок) │   └────────────┬──────────┘
        │  • Trains Service    (1RM, прогресс)   │                │
        │  • Nutrition Service (КБЖУ, советы)    │   saga commands │ responses
        │  • Notification Service (Email/Push)  │◄───────────────┘
        │  • Recommendation Service (AI-лента)   │
        └───────────────────┬────────────────────┘
                             │
                  ┌──────────┼──────────────┬─────────────┐
                  ▼          ▼              ▼             ▼
              Kafka     PostgreSQL        Redis      Elasticsearch
           (событийная   (своя БД       (кэш, saga    (full-text +
            шина между   на сервис)      state)        kNN-поиск)
            сервисами)
```

> Каждый прямоугольник — отдельный репозиторий с собственным CI/CD, Dockerfile и Kubernetes-манифестами.

---

## 🔁 Saga: согласованность данных без распределённых транзакций

Самая «взрослая» часть системы. При регистрации пользователя нужно атомарно (с точки зрения бизнес-логики) выполнить четыре шага в разных сервисах: создать пользователя → отправить уведомление → создать тренировочный кабинет → рассчитать план питания. Двухфазных коммитов между сервисами нет — вместо этого **Saga Orchestrator** ведёт процесс через Kafka, с persisted состоянием в Postgres/Redis и явной компенсацией при отказе любого шага.

Сценарий с откатом (упрощённо):

```
UserCreatedEvent (Kafka) → Saga Orchestrator
  1. SagaInstance создаётся, idempotency-check по correlationId
  2. → Notification:  SEND_NOTIFICATION        ← success
  3. → Trains:        CREATE_CABINET           ← success
  4. → Nutrition:     CALCULATE_NUTRITION      ← FAILURE
  5. ← Trains:        ROLLBACK_CABINET (compensation)
  6. ← Notification:  ROLLBACK_NOTIFICATION (compensation)
  7. Статус саги → COMPENSATED
```

Что в коде, а не только в схеме:
- идемпотентность по `correlationId` (повторная доставка Kafka-сообщения не запускает сагу дважды);
- персистентный конечный автомат состояний (`STARTED → ...→ COMPLETED / COMPENSATED / FAILED`) в Postgres (Flyway-миграции) и Redis;
- `StepHandler`-интерфейс с forward/rollback методами на каждый шаг — новый шаг саги добавляется без изменения оркестратора (Open/Closed);
- `SagaTimeoutMonitor` — детект «зависших» саг и принудительный откат;
- **транзакционный Outbox** в каждом сервисе-участнике: событие пишется в той же транзакции, что и бизнес-данные, и публикуется в Kafka отдельным поллером — исключает потерю событий при падении между «сохранить в БД» и «отправить в Kafka».

---

## 🧩 Карта микросервисов

| Сервис | Репозиторий | Зона ответственности | Ключевые технологии |
|---|---|---|---|
| 🌐 **API Gateway** | [API_Gateway](https://github.com/Maru3022/API_Gateway) | Единая точка входа, маршрутизация, JWT-аутентификация, circuit breaker, rate-limit-friendly прокси | Spring Cloud Gateway, Resilience4j, JJWT, Redis (reactive), Micrometer Tracing (Zipkin) |
| 🔎 **Eureka Server** | [Eureka-server](https://github.com/Maru3022/Eureka-server) | Service Discovery, HA peer-кластер (peer1/peer2) | Netflix Eureka, Kustomize (single-node / peer-cluster) |
| 🔁 **Saga Orchestrator** | [Saga-Orchestrator](https://github.com/Maru3022/Saga-Orchestrator) | Координация распределённых бизнес-транзакций, компенсации, таймауты | Spring Kafka, Redis, PostgreSQL + Flyway, Outbox |
| 🏋️ **Training Service** | [Training-Servive](https://github.com/Maru3022/Training-Servive) | CRUD тренировок, упражнений, подходов; bulk-загрузка для нагрузочных сценариев | Spring Data JPA, PostgreSQL, Redis, Kafka, OpenAPI/Swagger |
| 🔢 **Trains Service** | [Trains-Service](https://github.com/Maru3022/Trains-Service) | Калькулятор 1ПМ (one-rep max), таймер отдыха, прогресс и статистика пользователя | Spring Boot, PostgreSQL, Kafka, Outbox, k6 (нагрузочное тестирование) |
| 🥗 **Nutrition Service** | [Training-Nutrition](https://github.com/Maru3022/Training-Nutrition) | Расчёт КБЖУ, дневник питания, персонализированные советы, полнотекстовый поиск советов | PostgreSQL, Elasticsearch, Redis, Kafka, WebFlux |
| 🔔 **Notification Service** | [Training_Notification](https://github.com/Maru3022/Training_Notification) | Многоканальные уведомления (Email/Telegram/Firebase Push), еженедельные отчёты | Spring Mail, Thymeleaf, Firebase Admin SDK, Kafka, Redis-кэш получателей |
| 🤖 **Recommendation Service** | [Recommendation-Service](https://github.com/Maru3022/Recommendation-Service) | Персонализированная лента (гибридный ранжировщик), социальный граф, AI-семантический поиск | Spring AI (OpenAI), Elasticsearch kNN, Redis, PostgreSQL, React-фронтенд |

---

## 🧠 Инженерные решения, которые стоит заметить

### Event-Driven Architecture вместо синхронных REST-цепочек
Сервисы не дёргают друг друга по HTTP в цепочку (что плодит каскадные отказы), а публикуют события в Kafka. Training Service публикует `TrainingCreatedEvent` — Notification Service и Recommendation Service реагируют асинхронно, каждый со своей скоростью и без знания о существовании друг друга.

### AI / RAG поверх векторного поиска
Recommendation Service не ограничивается классическим collaborative filtering. `EmbeddingService` считает 1536-мерные OpenAI-эмбеддинги для постов и пользовательских запросов, `SemanticSearchService` гоняет kNN-поиск в Elasticsearch с фолбэком на `multi_match`, а GPT-4o-mini генерирует объяснение релевантности результата — то есть реализован полноценный RAG-пайплайн, а не обёртка над одним API-вызовом.

### Гибридный ранжировщик ленты
Финальный скор поста считается явной взвешенной формулой:

```
score = 0.35·social + 0.25·collaborative + 0.20·content + 0.15·trending + 0.05·freshness
```

Веса вынесены в конфиг (`recommendation.feed.weights.*`) — ранжирование можно A/B-тестировать без пересборки. Поверх есть freshness-decay (`exp(-λ·ageHours)`) и diversity guard (не больше двух постов одного автора на страницу).

### Безопасность на границе системы
API Gateway проверяет JWT на внешней границе, но не должен быть единственной границей авторизации: внутренние сервисы должны проверять права на свои операции и объекты, а их endpoints — быть недоступными из внешней сети. Не доверяйте пользовательским `X-User-Id`, `X-Roles` и похожим заголовкам как доказательству личности; identity-контекст должен поступать только от проверенного доверенного компонента или через аутентифицированное взаимодействие сервисов.

### Отказоустойчивость
Circuit breaker (Resilience4j) на Gateway с fallback-контроллером — при падении одного сервиса остальная система не ложится каскадом. Eureka развернута в peer-кластере из двух нод для исключения единой точки отказа в Service Discovery.

### Observability как часть архитектуры, а не «добавим потом»
- Сквозной **correlation-id** прокидывается через Gateway-фильтр в каждый запрос и попадает в structured-логи (Logstash JSON encoder);
- **Distributed tracing** через Micrometer Tracing + Zipkin/Brave;
- **Prometheus + Grafana** дашборды для Gateway, Trains Service, Recommendation Service;
- **Loki + Promtail** для централизованного сбора логов в Recommendation Service;
- готовые `alerts.yml` для Alertmanager.

### DevSecOps в каждом из 8 пайплайнов
GitHub Actions пайплайны (200–460 строк YAML каждый) не ограничиваются `mvn test`. В них есть:

| Инструмент | Назначение |
|---|---|
| **Trivy** (filesystem + image scan) | поиск CVE в зависимостях и Docker-образе |
| **OWASP Dependency-Check** | аудит уязвимостей Maven-зависимостей |
| **CodeQL** | статический анализ безопасности кода |
| **CycloneDX** | генерация SBOM (Software Bill of Materials) |
| **Checkstyle** | контроль стиля кода |
| **PIT (Pitest)** | mutation-тестирование — проверка качества самих тестов, а не только покрытия |
| **JaCoCo** | code coverage |

### Kubernetes как первоклассный таргет деплоя, а не Dockerfile «для галочки»
Манифесты включают `HorizontalPodAutoscaler`, `PodDisruptionBudget`, `NetworkPolicy`, `ServiceAccount`, `Ingress`, а в Notification и Recommendation Service — **Kustomize-оверлеи** под dev/staging/production с раздельными патчами вместо копипасты YAML.

### Нагрузочное тестирование, а не «вроде бы работает»
k6-скрипты стресс-тестируют Training/Trains-сервисы; в README Nutrition Service отдельно зафиксирован результат — **100% стабильность системы при 15 000 одновременных пользователей**.

---

## 🛠 Полный технологический стек

| Категория | Технологии |
|---|---|
| **Язык / платформа** | Java 17 / 21, Spring Boot 3.x |
| **Микросервисы / инфраструктура** | Spring Cloud Gateway, Netflix Eureka (HA), Resilience4j (circuit breaker) |
| **Асинхронность / интеграция** | Apache Kafka, Outbox Pattern, Saga Pattern (orchestration + compensation) |
| **Данные** | PostgreSQL (Flyway), Redis (cache + state), Elasticsearch (full-text + kNN vector search) |
| **AI / ML** | Spring AI, OpenAI Embeddings (1536-dim), GPT-4o-mini (RAG explanations), kNN semantic search |
| **Безопасность** | JWT (JJWT), Spring Security, Trivy, OWASP Dependency-Check, CodeQL, CycloneDX SBOM |
| **Observability** | Prometheus, Grafana, Loki + Promtail, Micrometer Tracing, Zipkin/Brave, Logstash JSON logging |
| **Тестирование** | JUnit 5, Mockito, MockMvc, H2, embedded-redis, Awaitility, k6 (нагрузочное), PIT (mutation testing) |
| **CI/CD** | GitHub Actions (8 независимых pipeline'ов), Checkstyle, JaCoCo |
| **Контейнеризация / оркестрация** | Docker, Kubernetes, Kustomize (base/overlays: dev / staging / prod), HPA, PDB, NetworkPolicy |
| **Документация API** | OpenAPI 3 / Swagger UI во всех бизнес-сервисах |
| **Frontend** | React (демо-клиент для Recommendation Service: лента, выбор пользователя, карточки постов) |

---

## 🚀 Быстрый старт

```bash
# 1. Клонировать все сервисы
git clone https://github.com/Maru3022/Eureka-server.git
git clone https://github.com/Maru3022/API_Gateway.git
git clone https://github.com/Maru3022/Saga-Orchestrator.git
git clone https://github.com/Maru3022/Training-Servive.git
git clone https://github.com/Maru3022/Trains-Service.git
git clone https://github.com/Maru3022/Training-Nutrition.git
git clone https://github.com/Maru3022/Training_Notification.git
git clone https://github.com/Maru3022/Recommendation-Service.git

# 2. Поднять инфраструктуру (Postgres, Redis, Kafka, Elasticsearch)
#    — docker-compose описан в каждом сервисе индивидуально,
#      Recommendation-Service дополнительно поднимает observability-стек:
cd Recommendation-Service && docker compose -f docker-compose.yml -f docker-compose.observability.yml up -d

# 3. Запустить сервисы в порядке: Eureka → API Gateway → бизнес-сервисы → Saga Orchestrator
./mvnw spring-boot:run   # в каждом сервисе из его директории
```

Полезные точки входа после запуска:
- Eureka Dashboard — `http://localhost:8761`
- API Gateway health — `http://localhost:8075/actuator/health`
- Swagger UI бизнес-сервисов — `http://localhost:<port>/swagger-ui/index.html`
- Grafana (Recommendation Service) — `http://localhost:3000`. Учётные данные локальной Grafana — только для изолированной разработки; не используйте известные значения по умолчанию в общей или production-среде. Перед внешним доступом задайте уникальный пароль через secret manager и ограничьте доступ к management-интерфейсу.

> Production-деплой каждого сервиса описан в его собственном `k8s/` каталоге и `DEPLOYMENT.md`.

---

## 📂 Репозитории проекта

| # | Сервис | Ссылка |
|---|---|---|
| 1 | API Gateway | https://github.com/Maru3022/API_Gateway |
| 2 | Eureka Server | https://github.com/Maru3022/Eureka-server |
| 3 | Saga Orchestrator | https://github.com/Maru3022/Saga-Orchestrator |
| 4 | Training Service | https://github.com/Maru3022/Training-Servive |
| 5 | Trains Service | https://github.com/Maru3022/Trains-Service |
| 6 | Nutrition Service | https://github.com/Maru3022/Training-Nutrition |
| 7 | Notification Service | https://github.com/Maru3022/Training_Notification |
| 8 | Recommendation Service | https://github.com/Maru3022/Recommendation-Service |

---

## 🎯 Зачем этот проект существует

Это пет-проект, осознанно спроектированный как полигон для практик, которые в реальных компаниях редко доверяют разработчику без трек-рекорда: оркестрация саг, событийная согласованность, observability, DevSecOps-пайплайны, AI-поиск. Цель — не «ещё один CRUD», а демонстрация того, как проектируются и эксплуатируются распределённые системы, когда нужно думать про отказы, нагрузку и согласованность данных, а не только про happy path.
