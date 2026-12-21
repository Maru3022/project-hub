<div align="center">

# FitFlow — микросервисная фитнес-платформа

**Портфолио-проект распределённой системы на Java / Spring Boot**

8 отдельных сервисных репозиториев · Kafka · PostgreSQL · Redis · Elasticsearch · Eureka · Docker · Kubernetes · GitHub Actions

</div>

---

## О проекте

FitFlow — учебно-инженерный проект, на котором отрабатываются архитектура микросервисов, асинхронное взаимодействие, согласованность данных, отказоустойчивость, наблюдаемость и DevSecOps.

Это **не заявление о готовой production-системе**. Здесь отдельно отмечаются работающие сценарии, проверки CI и конфигурации, которые пока не подтверждены полноценным runtime-тестом. Публичный облачный деплой, домен, TLS и внешняя инфраструктура не входят в текущую цель проекта.

## Архитектура

- **API Gateway** — единая точка входа, JWT и маршрутизация.
- **Eureka Server** — регистрация и обнаружение сервисов.
- **Saga Orchestrator** — координация распределённых операций, retry и компенсации; развивается также Temporal-сценарий.
- **Training Service** — тренировки и связанные данные.
- **Trains Service** — расчёты и прогресс тренировок.
- **Nutrition Service** — питание и рекомендации по КБЖУ.
- **Notification Service** — email и другие каналы уведомлений.
- **Recommendation Service** — персонализированная лента и семантический поиск.

Kafka используется для событийного взаимодействия. PostgreSQL хранит транзакционные данные, Redis используется для кэша и отдельных сценариев состояния, Elasticsearch — для поиска. Конкретный набор зависимостей различается по сервисам.

## Проверенное на уровне CI и изолированных runtime-сценариев

### Nginx: изолированный нагрузочный smoke

В CI успешно прошёл запуск [Nginx validation run #49223791584](https://github.com/Maru3022/fitflow-local/actions/runs/49223791584):

- 6 120 783 HTTP-запроса;
- до 50 виртуальных пользователей;
- 0% HTTP failures;
- 100% checks;
- p95 около 2,02 ms.

**Граница результата:** тест проверял изолированный Nginx health endpoint. Это не нагрузочный тест полного пути Client → Nginx → API Gateway → бизнес-сервисы и не доказательство пропускной способности всей платформы.

### Service discovery и интеграционные сценарии

В изолированном CI runtime E2E проверялись Gateway-маршруты к сервисам через Eureka, отказ и восстановление Training Service, поведение circuit breaker, отдельные Kafka/outbox сценарии, устойчивость данных PostgreSQL после перезапуска, а также проверки метрик, логов и трассировок.

Последний подтверждённый интеграционный запуск: [fitflow-local run #49223791586](https://github.com/Maru3022/fitflow-local/actions/runs/49223791586).

Это покрывает конкретные интеграционные сценарии, но **не означает, что все бизнес-процессы всех восьми сервисов прошли сквозной E2E**.

### Saga и Notification

- [Saga PR #11](https://github.com/Maru3022/Saga-Orchestrator/pull/11) добавляет Temporal CreateProgram Kafka E2E. В описании PR зафиксированы 58 unit-тестов, 1 application test и 3 workflow integration tests. Перезапуск Worker и восстановление после реального отказа участников отдельно не подтверждены.
- [Notification PR #12](https://github.com/Maru3022/Training_Notification/pull/12) прошёл CI, CodeQL, Trivy, Gitleaks и сканирование runtime image. Реальная регистрация Notification в интегрированном runtime должна подтверждаться отдельным E2E.
- [Notification PR #11](https://github.com/Maru3022/Training_Notification/pull/11) развивает безопасное восстановление доставки, обработку DLT и идемпотентность.

## HA и балансировка: конфигурация ≠ доказанная отказоустойчивость

- [fitflow-local PR #19](https://github.com/Maru3022/fitflow-local/pull/19) содержит hardening Nginx, нагрузочные smoke-скрипты и Kubernetes ingress HA-конфигурацию. PR открыт и не влит.
- [API_Gateway PR #12](https://github.com/Maru3022/API_Gateway/pull/12) добавляет настройки распределения Gateway-подов, rolling update и PodDisruptionBudget. PR открыт и не влит.

Эти изменения подготавливают и валидируют конфигурацию. Рендеринг Kubernetes-манифестов и CI-проверка **не доказывают** отказоустойчивость реального многонодового кластера. Проверка физически независимых узлов и failure domains не заявляется.

## Elasticsearch: частичное обновление уже есть в PR

В default branch `fitflow-local` и в standalone Compose Recommendation-Service ещё закреплён Elasticsearch `8.12.0`. Однако это уже исправлено в интеграционной ветке [fitflow-local PR #19](https://github.com/Maru3022/fitflow-local/pull/19): её root Compose и `compose.eureka-e2e.yaml` используют Elasticsearch `9.2.5`, а `runtime-manifest.json` фиксирует совместимые Spring Boot 4 / Spring Cloud 2025.1.5 revisions сервисов. Изолированный runtime E2E [run #49223791586](https://github.com/Maru3022/fitflow-local/actions/runs/49223791586) прошёл успешно с этим образом для покрытого набора сервисов.

Standalone `Recommendation-Service/docker-compose.yml` теперь также обновлён до `9.2.5` в [PR #22](https://github.com/Maru3022/Recommendation-Service/pull/22); в PR добавлена отдельная CI-проверка запуска Elasticsearch, создания индекса, записи документа и поиска. На момент этой редакции workflow ещё выполняется, поэтому результат проверки пока pending. До прохождения CI и merge default branches всё ещё сохраняют старые Compose-значения. Отдельно нужно доказать runtime-интеграцию Nutrition/Notification/Saga: текущий Eureka runtime E2E их не поднимает, хотя dependency-convergence job анализирует их зависимости.

Официальная матрица Spring Data указывает Elasticsearch 9.2.2 для release train 2025.1; FitFlow E2E использует более новый patch `9.2.5`. Поэтому не нужно создавать ещё один дублирующий bump в fitflow-local — нужно завершить согласование standalone Compose и расширить runtime-покрытие. [Spring Data compatibility matrix](https://docs.spring.io/spring-data/elasticsearch/reference/elasticsearch/versions.html).

Локальная инфраструктура пока не является единым runtime-профилем для всех расширенных сценариев. Корневой `fitflow-local/compose.yaml` не включает Temporal Server по умолчанию; [fitflow-local PR #20](https://github.com/Maru3022/fitflow-local/pull/20) добавляет отдельный opt-in Temporal overlay, который требует Saga feature branch и ещё ожидает CI. Prometheus/Grafana/Loki остаются в отдельном Recommendation observability Compose overlay, а не в корневом Compose. Поэтому полный observability stack и Temporal orchestration не поднимаются одной командой `docker compose up`.

## Reliability pass — 21 декабря 2026

В отдельных открытых PR выполнены дополнительные исправления. Они **не входят в default branches до merge**:

- [API Gateway PR #5](https://github.com/Maru3022/API_Gateway/pull/5): user-aware rate limiting, защита media downloads и усиление trust boundary.
- [Training Service PR #11](https://github.com/Maru3022/Training-Servive/pull/11): transactional Outbox/Inbox, безопасный захват событий и восстановление обработки.
- [Trains Service PR #10](https://github.com/Maru3022/Trains-Service/pull/10): исправлен PostgreSQL SKIP LOCKED query; добавлены HA-настройки.
- [Nutrition PR #4](https://github.com/Maru3022/Training-Nutrition/pull/4): Flyway schema management, Hibernate schema validation, retryable Outbox и корректный baseline при отсутствии пользовательских измерений.
- [Notification PR #11](https://github.com/Maru3022/Training_Notification/pull/11): lease-based Outbox recovery, bounded retry/backoff, idempotent delivery; synthetic weekly reports выключены по умолчанию.
- [Saga PR #6](https://github.com/Maru3022/Saga-Orchestrator/pull/6): асинхронные ошибки Kafka теперь наблюдаются с ограниченным timeout; CI прошёл.
- [Recommendation PR #22](https://github.com/Maru3022/Recommendation-Service/pull/22): исправлены Redis cache key и пагинация cached feed; добавлены regression tests.
- [fitflow-local PR #21](https://github.com/Maru3022/fitflow-local/pull/21): full Compose workflow закрепляет точные revisions сервисов и проверяет доставку регистрационного email через Mailpit.

Service-level CI подтверждён для Recommendation, Notification, Saga, Training, Trains и Nutrition. Проверки безопасности Nutrition ещё выполняются отдельно.

Новый full Compose runtime smoke [run #50740560472](https://github.com/Maru3022/fitflow-local/actions/runs/50740560472) собирает 16 сервисов на этих revisions и проверяет сквозную доставку уведомления. На момент этой редакции run ещё выполняется, поэтому его нельзя считать успешным доказательством интеграции.

## Ограничения текущего статуса

1. Нет подтверждения полного бизнес-E2E для каждого сервиса и каждой критичной цепочки.
2. Нет доказательства реальной многонодовой HA-эксплуатации.
3. Nginx benchmark относится к изолированному endpoint, а не к полной системе.
4. Часть улучшений находится в открытых PR и ещё не входит в `main`.
5. Root CI репозитория `fitflow-local` проверяет Compose-модель и синтаксис PowerShell-скриптов; сам по себе он не поднимает и не тестирует всю платформу.

Статусы нужно читать по конкретным PR и workflow runs, а не по общему бейджу или наличию Kubernetes YAML.

## Репозитории

| Компонент | Репозиторий |
|---|---|
| API Gateway | [API_Gateway](https://github.com/Maru3022/API_Gateway) |
| Service Discovery | [Eureka-server](https://github.com/Maru3022/Eureka-server) |
| Saga Orchestrator | [Saga-Orchestrator](https://github.com/Maru3022/Saga-Orchestrator) |
| Training Service | [Training-Servive](https://github.com/Maru3022/Training-Servive) |
| Trains Service | [Trains-Service](https://github.com/Maru3022/Trains-Service) |
| Nutrition Service | [Training-Nutrition](https://github.com/Maru3022/Training-Nutrition) |
| Notification Service | [Training_Notification](https://github.com/Maru3022/Training_Notification) |
| Recommendation Service | [Recommendation-Service](https://github.com/Maru3022/Recommendation-Service) |
| Local infrastructure and CI | [fitflow-local](https://github.com/Maru3022/fitflow-local) |

## Технологии

Java 17/21 (в зависимости от сервиса), Spring Boot, Spring Cloud Gateway, Eureka, Spring Kafka, PostgreSQL, Flyway, Redis, Elasticsearch, Docker Compose, Kubernetes/Kustomize, GitHub Actions, Prometheus, Grafana, Loki, Jaeger / OpenTelemetry, k6.

## Локальная разработка

Точка входа для локальной инфраструктуры — репозиторий [fitflow-local](https://github.com/Maru3022/fitflow-local). Перед запуском следует свериться с актуальными `.env.example`, Compose-файлом и README соответствующего сервиса. Не следует считать старые команды или значения development credentials пригодными для общего или внешнего окружения.

---

**Цель FitFlow** — показать не только написание микросервисов, но и инженерную работу с интеграциями, отказами, диагностикой, тестированием и безопасностью. Все заявления о готовности должны опираться на воспроизводимые проверки.
