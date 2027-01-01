<div align="center">

# 🏋️ FitFlow

### Микросервисная fitness-платформа на Java и Spring

**Тренировки · питание · уведомления · рекомендации · распределённые процессы**

[Сервисы](#-карта-репозиториев) · [Архитектура](#-архитектура) · [Saga](#-регистрация-и-saga) · [Локальный запуск](#-быстрый-локальный-запуск) · [Проверки](#-инженерные-практики-и-проверки)

![Java](https://img.shields.io/badge/Java-17%20%2F%2021-orange?logo=openjdk)
![Spring](https://img.shields.io/badge/Spring%20Boot-microservices-6DB33F?logo=springboot)
![Kafka](https://img.shields.io/badge/Kafka-event%20driven-231F20?logo=apachekafka)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-persistence-4169E1?logo=postgresql)
![Redis](https://img.shields.io/badge/Redis-cache-DC382D?logo=redis)
![Elasticsearch](https://img.shields.io/badge/Elasticsearch-search-005571?logo=elasticsearch)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)
![Kubernetes](https://img.shields.io/badge/Kubernetes-manifests-326CE5?logo=kubernetes)

</div>

---

## 👋 О проекте

**FitFlow** — учебно-инженерная микросервисная платформа для работы с тренировками, питанием и фитнес-контентом. Репозитории разделены по зонам ответственности: у сервисов собственный код, конфигурация, проверки и документация; этот проект служит архитектурной картой и точкой входа.

Здесь можно посмотреть не только CRUD API, но и практические задачи распределённой разработки: discovery, event-driven взаимодействие, Saga orchestration, Transactional Outbox, кэширование, наблюдаемость, контейнеризацию и CI/security checks.

> **Важно о статусе:** наличие Docker/Kubernetes-конфигурации и зелёных CI-запусков не означает, что система уже развёрнута в публичном production или имеет подтверждённый production SLA. Для внешнего окружения отдельно потребуются проверенные секреты, TLS/ingress, сетевые политики, резервное копирование, мониторинг и эксплуатационные процедуры.

## 🧭 Быстрый маршрут

| Хочу… | Перейти |
|---|---|
| Понять общую архитектуру | [Диаграмма системы](#-архитектура) |
| Посмотреть каждый микросервис | [Карта репозиториев](#-карта-репозиториев) |
| Разобраться в распределённой регистрации | [Saga flow](#-регистрация-и-saga) |
| Запустить систему локально | [fitflow-local](https://github.com/Maru3022/fitflow-local) |
| Проверить CI и security workflow | [GitHub Actions во всех репозиториях](#-инженерные-практики-и-проверки) |

## 🗺 Архитектура

```mermaid
flowchart TB
    User[Пользователь] --> Frontend[React Frontend]
    Frontend --> Gateway[API Gateway]
    User -->|API clients| Gateway

    Gateway -->|service lookup| Eureka[(Eureka Server)]
    Gateway --> Training[Training Service]
    Gateway --> Trains[Trains Service]
    Gateway --> Nutrition[Nutrition Service]
    Gateway --> Notification[Notification Service]
    Gateway --> Recommendation[Recommendation Service]
    Gateway --> Saga[Saga Orchestrator]

    Training <--> Kafka{{Apache Kafka}}
    Trains <--> Kafka
    Nutrition <--> Kafka
    Notification <--> Kafka
    Recommendation <--> Kafka
    Saga <--> Kafka

    Training --> Postgres[(PostgreSQL)]
    Trains --> Postgres
    Nutrition --> Postgres
    Notification --> Postgres
    Saga --> Postgres

    Training --> Redis[(Redis)]
    Trains --> Redis
    Nutrition --> Redis
    Recommendation --> Redis
    Saga --> Redis
    Recommendation --> Elastic[(Elasticsearch)]
    Nutrition --> Elastic
```

### Основные архитектурные зоны

| Зона | Компоненты | Назначение |
|---|---|---|
| Edge | Frontend, API Gateway | Клиентский интерфейс, маршрутизация, JWT-проверка и общие фильтры |
| Discovery | Eureka Server | Регистрация и поиск экземпляров сервисов |
| Business | Training, Trains, Nutrition, Notification, Recommendation | Независимые доменные области |
| Coordination | Saga Orchestrator | Управление последовательностью шагов и компенсациями |
| Messaging | Apache Kafka | Асинхронные события и команды |
| Storage | PostgreSQL, Redis, Elasticsearch | Реляционные данные, кэш/состояние и поиск |
| Local runtime | fitflow-local | Сборка и запуск интеграционного окружения |

## 🧩 Карта репозиториев

Восемь сервисных репозиториев образуют основную backend-часть. Отдельные репозитории содержат общую документацию и локальный интеграционный runtime.

| Компонент | Репозиторий | Ответственность | Локальный порт из документации |
|---|---|---|---:|
| 🌐 API Gateway | [API_Gateway](https://github.com/Maru3022/API_Gateway) | Единая точка входа, маршрутизация, JWT, rate limiting, circuit breaker | 8075 |
| 🔎 Eureka Server | [Eureka-server](https://github.com/Maru3022/Eureka-server) | Service discovery, single-node и peer-cluster режимы | 8761 |
| 🔁 Saga Orchestrator | [Saga-Orchestrator](https://github.com/Maru3022/Saga-Orchestrator) | Координация шагов Saga, retry, timeout и компенсации | 8090 |
| 🏋️ Training Service | [Training-Servive](https://github.com/Maru3022/Training-Servive) | Тренировки, подходы, упражнения и пользовательские кабинеты | 8085 |
| 📈 Trains Service | [Trains-Service](https://github.com/Maru3022/Trains-Service) | Логи тренировок, 1RM и статистика прогресса | 8035 |
| 🥗 Nutrition Service | [Training-Nutrition](https://github.com/Maru3022/Training-Nutrition) | Дневник питания, КБЖУ и советы | 8083 |
| 🔔 Notification Service | [Training_Notification](https://github.com/Maru3022/Training_Notification) | Email и подключаемые Telegram/Firebase каналы | 8086 |
| 🤖 Recommendation Service | [Recommendation-Service](https://github.com/Maru3022/Recommendation-Service) | Персональная лента, социальный граф и semantic search | 8026 |
| 🧪 Local Runtime | [fitflow-local](https://github.com/Maru3022/fitflow-local) | Docker Compose, health checks и интеграционный smoke test | Frontend 5173 |
| 📚 Project Hub | [project-hub](https://github.com/Maru3022/project-hub) | Архитектурная карта и документация проекта | — |

## 🔄 Регистрация и Saga

Создание пользователя затрагивает несколько независимых сервисов. Вместо общей транзакции между базами используется orchestration-based Saga: оркестратор выполняет шаги, получает ответы и при ошибке запускает компенсации для уже выполненных действий.

```mermaid
sequenceDiagram
    participant Event as user.created
    participant Saga as Saga Orchestrator
    participant Notify as Notification
    participant Cabinet as Cabinet / Training
    participant Nutrition as Nutrition

    Event->>Saga: start CREATE_PROGRAM
    Saga->>Notify: send notification
    Notify-->>Saga: result
    Saga->>Cabinet: create cabinet
    Cabinet-->>Saga: result
    Saga->>Nutrition: calculate nutrition
    Nutrition-->>Saga: result
    alt all steps succeed
        Saga->>Saga: mark COMPLETED
    else a step fails
        Saga->>Cabinet: compensate completed step
        Saga->>Notify: compensate completed step
        Saga->>Saga: mark COMPENSATED / FAILED
    end
```

### Что важно в реализации

- **Идемпотентность:** повторная доставка команды или события не должна повторно выполнять уже зафиксированный шаг.
- **Transactional Outbox:** сервис сначала записывает событие в ту же транзакцию, что и бизнес-изменение, а отдельный процесс публикует его в Kafka.
- **Компенсация:** бизнес-откат моделируется отдельными командами, а не ручной правкой нескольких баз.
- **Timeout и retry:** долгие и неуспешные шаги обрабатываются контролируемо, а не оставляются навсегда в промежуточном состоянии.

Подробности и границы конкретных flow описаны в [Saga-Orchestrator README](https://github.com/Maru3022/Saga-Orchestrator#readme) и README сервисов-участников.

## 🧠 Инженерные практики и проверки

| Практика | Где применяется |
|---|---|
| API Gateway | Централизованная маршрутизация, JWT validation и общие edge-фильтры |
| Service discovery | Eureka registry и Eureka clients |
| Event-driven integration | Kafka topics между сервисами |
| Saga orchestration | Последовательные шаги и компенсирующие операции |
| Transactional Outbox | Надёжная публикация доменных событий |
| Caching | Redis в сервисах, которым нужен быстрый доступ к данным/состоянию |
| Search | Elasticsearch для текстового и векторного поиска |
| Observability | Actuator, Micrometer, Prometheus, Grafana, tracing/logging по составу сервисов |
| Delivery | Docker, Compose, Kubernetes manifests, Kustomize |
| Quality & Security | GitHub Actions, тесты, security scans и dependency checks по workflow каждого репозитория |
| Documentation CI | В project-hub проверяются структура README, Mermaid-диаграмма, локальные ссылки и баланс Markdown-блоков |

<details>
<summary><strong>Как проверить статус workflow</strong></summary>

Статусы меняются вместе с ветками и коммитами. Поэтому ориентируйтесь на последний запуск нужной ветки и конкретный commit SHA, а не на старые зелёные записи в истории.

- [Training-Servive Actions](https://github.com/Maru3022/Training-Servive/actions)
- [Training_Notification Actions](https://github.com/Maru3022/Training_Notification/actions)
- [Training-Nutrition Actions](https://github.com/Maru3022/Training-Nutrition/actions)
- [Trains-Service Actions](https://github.com/Maru3022/Trains-Service/actions)
- [Recommendation-Service Actions](https://github.com/Maru3022/Recommendation-Service/actions)
- [API_Gateway Actions](https://github.com/Maru3022/API_Gateway/actions)
- [Eureka-server Actions](https://github.com/Maru3022/Eureka-server/actions)
- [Saga-Orchestrator Actions](https://github.com/Maru3022/Saga-Orchestrator/actions)
- [fitflow-local Actions](https://github.com/Maru3022/fitflow-local/actions)
- [project-hub Actions](https://github.com/Maru3022/project-hub/actions)

Зелёный CI подтверждает выполнение настроенных проверок для конкретного коммита; он не заменяет ручную проверку сценариев, review конфигурации и реальное production-развёртывание.

</details>

### Security boundaries and identity trust

API Gateway performs authentication at the external edge, but that is not a substitute for authorization inside each business service. Services must verify permissions and resource ownership for their own operations; internal endpoints should not be exposed directly to untrusted networks.

Headers such as `X-User-Id`, `X-Roles`, and similar identity claims are untrusted when supplied by a client. The edge must strip client-provided identity headers and inject trusted context only after successful authentication. Internal service-to-service identity must be protected by an authenticated trust mechanism and network restrictions; a private Docker/Kubernetes network alone is not proof of caller identity.

## ⚡ Быстрый локальный запуск

Для полного локального сценария используйте [fitflow-local](https://github.com/Maru3022/fitflow-local). Его Compose-конфигурация использует соседние каталоги репозиториев, поэтому клонируйте проекты в одну общую папку.

Пример структуры:

```text
FitFlow/
├── fitflow-local/
├── API_Gateway/
├── Eureka-server/
├── Saga-Orchestrator/
├── Training-Servive/
├── Trains-Service/
├── Training-Nutrition/
├── Training_Notification/
└── Recommendation-Service/
```

### Windows / PowerShell

```powershell
git clone https://github.com/Maru3022/fitflow-local.git
git clone https://github.com/Maru3022/API_Gateway.git
git clone https://github.com/Maru3022/Eureka-server.git
git clone https://github.com/Maru3022/Saga-Orchestrator.git
git clone https://github.com/Maru3022/Training-Servive.git
git clone https://github.com/Maru3022/Trains-Service.git
git clone https://github.com/Maru3022/Training-Nutrition.git
git clone https://github.com/Maru3022/Training_Notification.git
git clone https://github.com/Maru3022/Recommendation-Service.git

Set-Location fitflow-local
.\start.ps1
.\smoke-test.ps1
```

Подробности запуска, конфигурация .env и troubleshooting — в [README локального runtime](https://github.com/Maru3022/fitflow-local#readme).

## 📚 Документация по компонентам

Для каждого сервиса актуальные детали — endpoints, Kafka topics, переменные окружения, команды запуска и известные ограничения — находятся в его собственном README. Эта страница намеренно остаётся обзорной: она показывает, как компоненты связаны друг с другом, но не заменяет service-specific инструкции.

---

<div align="center">

**FitFlow — инженерный проект о том, как сервисы взаимодействуют, восстанавливаются и наблюдаются в распределённой системе.**

<sub>Architecture map · microservices · event-driven workflows</sub>

</div>


## Актуальные версии сервисов

Ниже приведены версии из `pom.xml` default branch каждого сервисного репозитория (состояние на 2 января 2027 года). Они не обязательно совпадают с версиями, закреплёнными для конкретного интеграционного прогона: для локального runtime точные commit SHA задаются в [runtime-manifest.json](https://github.com/Maru3022/fitflow-local/blob/main/runtime-manifest.json).

| Репозиторий | Java | Spring Boot | Spring Cloud |
|---|---:|---:|---:|
| [API_Gateway](https://github.com/Maru3022/API_Gateway) | 21 | 4.1.4 | 2025.1.6 |
| [Eureka-server](https://github.com/Maru3022/Eureka-server) | 21 | 3.5.14 | 2025.0.3 |
| [Saga-Orchestrator](https://github.com/Maru3022/Saga-Orchestrator) | 17 | 4.1.4 | 2025.1.6 |
| [Training-Servive](https://github.com/Maru3022/Training-Servive) | 17 | 4.1.4 | 2025.1.6 |
| [Trains-Service](https://github.com/Maru3022/Trains-Service) | 21 | 4.1.4 | 2025.1.5 |
| [Training-Nutrition](https://github.com/Maru3022/Training-Nutrition) | 21 | 4.1.4 | 2025.1.6 |
| [Training_Notification](https://github.com/Maru3022/Training_Notification) | 17 | 4.0.10 | 2025.1.5 |
| [Recommendation-Service](https://github.com/Maru3022/Recommendation-Service) | 21 | 4.1.4 | 2025.1.6 |

Версии default branch проверяйте по соответствующим `pom.xml`. Не заменяйте ими runtime pins автоматически: интеграционный набор должен использовать согласованные commit SHA и проходить сквозные проверки регистрации, маршрутизации и бизнес-сценариев.
