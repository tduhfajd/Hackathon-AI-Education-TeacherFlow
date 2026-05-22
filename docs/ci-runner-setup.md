# CI Runner — настройка GitLab CI на pet-server

> Авторство: 2026-05-19. Цель — поднять gold-set + antipattern gate (план D11) на каждый push/MR. Раннер крутится на том же pet-server, что и сам GitLab — это намеренно: dev-сервер один, экономим ресурсы, секреты не покидают периметр.

## Что мы знаем про твой сервер (фактический срез)

Я подключился через `ssh pet-server` и собрал:

| Параметр | Значение |
|---|---|
| OS | Ubuntu 22.04.5 LTS x86_64 |
| GitLab | в Docker-контейнере `gitlab` (healthy, uptime 5+ дней) |
| GitLab URL | `https://gitlab.vadimevgrafov.ru` (из `GITLAB_OMNIBUS_CONFIG`) |
| Container Registry | `https://registry.vadimevgrafov.ru` |
| SSH-порт GitLab | `2224` (см. `D9` в plan.md) |
| `gitlab-runner` бинарь | v17.11.0, установлен системно |
| systemd-сервис | `gitlab-runner.service` — **active**, юзер `gitlab-runner` |
| Конфиг раннера | `/etc/gitlab-runner/config.toml` (пуст / не зарегистрирован) |
| Docker | v28.3.3, юзер `gitlab-runner` в группе `docker` ✅ |
| reverse-proxy | `nginx-proxy` (jwilder) + `nginx-letsencrypt` |
| Свободно на `/` | 96 ГБ из 466 ГБ |

Что это означает практически: **бинарь раннера установлен и работает, но к GitLab он ещё не подключён**. Регистрация — единственное, что нужно сделать.

---

## Решение: Docker executor, локальный раннер

Я выбрал **Docker executor** (а не shell), потому что:

- Каждое CI-задание — изолированный контейнер, ничего не утекает между запусками; зависимости (Python 3.12, Tesseract) ставятся через Docker-образ, не пачкают хост.
- Кэш `pip` и `apt` живут в named volumes — следующая сборка стартует за ~10 секунд вместо ~3 минут.
- Когда Day 1+ добавит интеграционные тесты с Postgres/Redis — они подключатся через `services:` в `.gitlab-ci.yml` без изменения раннера.

Альтернатива — **shell executor** — отбрасываю: засоряет хост, нет изоляции между ветками, конфликты Python-версий со списком других контейнеров на сервере (AppFlowy, BSA, AI-contour и т.д.).

---

## Шаг 1. Проверь, что системный раннер действительно не зарегистрирован

На своём маке:

```bash
ssh pet-server 'sudo gitlab-runner list'
```

Ожидаемый ответ:

```
Listing configured runners                        ConfigFile=/etc/gitlab-runner/config.toml
```

(пустой — раннеров нет). Если внутри уже есть строка `teacherflow` — пропусти Шаг 3, читай Шаг 4 («Если раннер уже был»).

---

## Шаг 2. Создай проект в GitLab и получи registration token

1. Открой https://gitlab.vadimevgrafov.ru → **New project → Create blank project**.
   - Name: `teacherflow`
   - Namespace: `learning` (как в `D9` plan.md → `git@gitlab.vadimevgrafov.ru:2224/learning/teacherflow.git`)
   - Visibility: **Private**
   - **Не** инициализируй с README — у тебя уже локальный git history.

2. После создания: **Settings → CI/CD → Runners → Project runners → New project runner**:
   - Tags: `docker, teacherflow` ← важно, мы будем фильтровать по ним в `.gitlab-ci.yml`
   - Run untagged jobs: **off** (форсируем явные теги, чтобы случайно не запустить teacherflow-задание на чужом раннере)
   - Lock to current projects: **on**
   - Maximum job timeout: `1800` (30 мин — достаточно с запасом для goldset на async-GigaChat)

3. GitLab отдаст токен вида `glrt-XXXXXXXXXXXXXXXX`. Скопируй — он показывается **один раз**.

---

## Шаг 3. Зарегистрируй раннер на сервере

С мака:

```bash
ssh pet-server
```

На сервере (один command, не разбивай):

```bash
sudo gitlab-runner register \
  --non-interactive \
  --url "https://gitlab.vadimevgrafov.ru" \
  --token "glrt-XXXXXXXXXXXXXXXX" \
  --executor "docker" \
  --description "teacherflow-docker" \
  --docker-image "python:3.12-slim" \
  --docker-privileged="false" \
  --docker-volumes "/cache" \
  --docker-volumes "/var/run/docker.sock:/var/run/docker.sock"
```

Что эта команда делает:

- `--executor docker` — каждое задание в изолированном контейнере.
- `--docker-image python:3.12-slim` — дефолтный образ; `.gitlab-ci.yml` его переопределит, но без значения раннер падает.
- `--docker-volumes /cache` — named-volume для кэшей pip/apt между запусками.
- `--docker-volumes /var/run/docker.sock:/var/run/docker.sock` — нужно, **если потом захочешь** собирать Docker-образы прямо в CI (для деплоя). Не privileged-режим — DinD-сокет проще и легче. Если не планируешь — убери эту строку, защитнее.

Проверь:

```bash
sudo gitlab-runner list
sudo gitlab-runner verify
```

Должна появиться строка `teacherflow-docker ... Executor=docker`. В UI GitLab → **Settings → CI/CD → Runners** твой раннер становится зелёным со статусом «online».

---

## Шаг 4. Если раннер уже был зарегистрирован раньше

Удали и регистрируй заново — это безопасно:

```bash
sudo gitlab-runner unregister --all-runners
sudo systemctl restart gitlab-runner
# затем шаг 3
```

---

## Шаг 5. Закинь секреты в GitLab CI/CD Variables

**Settings → CI/CD → Variables → Add variable** — каждый по отдельности:

| Key | Value | Type | Flags |
|---|---|---|---|
| `GIGACHAT_AUTH_KEY` | `Y2xpZW50X2lkOmNsaWVudF9zZWNyZXQ=` (base64 из Sber Studio) | Variable | **Masked** ✅ |
| `GIGACHAT_SCOPE` | `GIGACHAT_API_B2B` | Variable | по желанию Protected |

Зачем флаги:

- **Protected** (опционально): переменная отдаётся **только** заданиям на protected-ветках (`main`). MR из feature-ветки **не получит** ключ → CI прогонит `goldset-smoke` (fake), а не live gate. Live gate на `main` после merge — обязателен.
- **Masked**: GitLab вычеркнет значение из job-логов, если оно случайно попадёт в stdout.

Чтобы live goldset gate работал **на каждом MR** (как в `CLAUDE.md`), снимите галочку **Protect variable** у `GIGACHAT_AUTH_KEY`. Иначе ключ доступен только pipeline на `main`.

⚠️ **Не коммить эти значения в `.env`**. Локально `.env` собираешь из `.env.example`, где они пустые.

Чтобы переменная стала Protected, ветка тоже должна быть Protected:
**Settings → Repository → Protected branches → main → Allowed to push: No one,
Allowed to merge: Maintainers**. Прямые push в `main` запрещены; все изменения
идут через merge request.

---

## Шаг 6. Подвяжи git remote и запушь

С мака:

```bash
cd ~/teacherflow
git remote add origin ssh://git@gitlab.vadimevgrafov.ru:2224/learning/teacherflow.git
git push -u origin main
```

Если просит SSH-ключ — добавь свой публичный ключ в **GitLab → User Settings → SSH Keys**.

После первичного bootstrap прямой push в `main` больше не используется. Рабочий
процесс: создать ветку, открыть merge request, дождаться CI и влить через merge.

---

## Шаг 7. Положи `.gitlab-ci.yml` в корень

В корне уже лежит Day 0 smoke pipeline. Он проверяет, что раннер, Docker executor,
editable-install и фикстурный evaluator работают. Полный gold-set gate включится
автоматически, когда появятся `tests/goldset.py` и `tests/antipattern.py`.

```yaml
# .gitlab-ci.yml
default:
  image: python:3.12-slim
  tags: [docker, teacherflow]   # ← ровно те же теги, что в Шаге 2

stages: [test]

variables:
  PIP_CACHE_DIR: /cache/pip
  LLM_BACKEND: fake
  GIGACHAT_ASYNC: "1"           # CI всегда на async — половинная цена

day0-smoke:
  stage: test
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH == "main"
  script:
    - python -m pip install --upgrade pip
    - pip install --quiet -e ".[dev]"
    - python -m compileall apps scripts
    - python scripts/eval_prompt.py --prompt analyzer --fixture m01
    - pytest -q -m fast
    - |
      # Live gate when GIGACHAT_AUTH_KEY is in the job env; MR without Protected
      # key falls back to goldset-smoke. See root .gitlab-ci.yml.
      if [ -f tests/goldset.py ] && [ -f tests/antipattern.py ]; then
        if [ -n "${GIGACHAT_AUTH_KEY:-}" ]; then
          TF_ALLOW_LIVE_LLM=1 LLM_BACKEND=gigachat GIGACHAT_CA_BUNDLE=infra/certs/russian_trusted_root_ca.crt \
            pytest tests/goldset.py tests/antipattern.py -q
        else
          LLM_BACKEND=fake pytest tests/goldset.py tests/antipattern.py -q
        fi
      else
        echo "Day 1 goldset gate is not wired yet; smoke checks passed."
      fi
  # GIGACHAT_AUTH_KEY из Project Variables. Protected = только main, не feature MR.
```

Что важно:

- `tags: [docker, teacherflow]` — без них задание попытается выполниться на дефолтном раннере группы (если такой есть) и упадёт с «no runner has these tags».
- `rules` — гейт срабатывает только на MR и push в `main`, не на feature-push. Это сжимает расход на GigaChat-токены.
- `LLM_BACKEND: fake` — Day 0 smoke не тратит GigaChat-токены. Когда появятся реальные gate-тесты, условный блок запускает их с `LLM_BACKEND=gigachat`.
- `GIGACHAT_ASYNC: "1"` — для будущего gold-set gate: половинная цена за счёт async-режима (план D10). На hot-path в проде он ставится в `0`.

---

## Шаг 8. Проверь обратную связь

Сделай заведомо невинный коммит и push в `main`. Через ~30 секунд в GitLab → **CI/CD → Pipelines** должен появиться успешный запуск `day0-smoke`. Это значит CI-цепочка собрана корректно.

Когда напишем настоящие `tests/goldset.py`, gate начнёт реально валить плохие промпты.

---

## Чек-лист готовности (распечатай / отметь)

- [ ] Шаг 1: `sudo gitlab-runner list` показывает пустой список
- [ ] Шаг 2: проект `learning/teacherflow` создан, registration token получен
- [ ] Шаг 3: `sudo gitlab-runner register` выполнен, `verify` прошёл
- [ ] Шаг 5: `GIGACHAT_AUTH_KEY` + `GIGACHAT_SCOPE` в Variables, **Protected + Masked**
- [ ] Шаг 5: `main` отмечена как Protected branch: push `No one`, merge `Maintainers`
- [ ] Шаг 6: первичный `git push -u origin main` прошёл; дальнейшие изменения идут только через MR
- [ ] Шаг 7: `.gitlab-ci.yml` в корне, `tags` совпадают с зарегистрированными
- [ ] Шаг 8: первый pipeline запустился (не важно — упал или прошёл, факт запуска == всё работает)

---

## Возможные грабли и как ловить

**Раннер не онлайн в UI.**
```bash
ssh pet-server 'sudo systemctl status gitlab-runner; sudo journalctl -u gitlab-runner -n 50 --no-pager'
```
Чаще всего — неправильный `--url` (со слэшем в конце или без https) или невалидный токен.

**Job висит в `pending` навсегда.**
Tags не совпадают. Проверь: в раннере (`Settings → CI/CD → Runners`) должны быть теги `docker, teacherflow`, в `.gitlab-ci.yml` — те же.

**`docker: Cannot connect to the Docker daemon at unix:///var/run/docker.sock`**
Юзер `gitlab-runner` не в группе `docker` — у нас он уже в ней (проверено), но если меняли — `sudo usermod -aG docker gitlab-runner && sudo systemctl restart gitlab-runner`.

**SSL-ошибки на GigaChat-вызовах в CI.**
GigaChat требует Минцифры root CA. В job script добавь:
```yaml
script:
  - curl -sSo /usr/local/share/ca-certificates/russian_trusted_root_ca.crt https://gu-st.ru/content/Other/doc/russian_trusted_root_ca.cer
  - update-ca-certificates
  - pytest ...
```
Или прокинь `GIGACHAT_CA_BUNDLE` в Variables и читай в коде.

**Сервер забит — `/dev/mapper/ubuntu--vg-ubuntu--lv 79% used`.**
Сейчас 96 ГБ свободно — запас есть, но Docker volumes раннера будут расти. Раз в неделю прогоняй:
```bash
ssh pet-server 'docker system prune -af --filter "until=168h"'
```

**Хочется параллелить пайплайны.**
В `/etc/gitlab-runner/config.toml` после регистрации увеличь `concurrent = 4` (по умолчанию 1). На pet-server есть запас CPU, но GigaChat-семафор всё равно ограничит реальную параллельность.

---

## Что НЕ делать

- ❌ Не ставь раннер на свой mac («shell executor + GigaChat»). Mac будет уходить в сон, секрет утечёт в `~/.bash_history`, и каждый push будет ждать, пока ты подключишь зарядник.
- ❌ Не клади `GIGACHAT_AUTH_KEY` в `.gitlab-ci.yml` напрямую — даже если репо приватный, диффы remember-everything.
- ❌ Не запускай раннер в `--docker-privileged=true` — privileged-контейнер == root на хосте. Для нашего use-case это не нужно.
