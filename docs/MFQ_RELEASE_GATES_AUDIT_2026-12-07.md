# Матч-Фактор: аудит и обязательные release gates

**Дата среза:** 2026-12-07  
**Рабочая ветка исправлений:** `mfq/revision-hard-gates-2026-12-07`  
**Draft PR:** #85, base `mfq-quantum-lab-service`  
**Production deployment:** не изменялся этой веткой.

Этот документ — рабочий реестр аудита и критериев допуска. Запись в документе сама по себе не означает, что функция работает. Статус **WORKS** допустим только после подтверждения реальным тестом на том окружении, где функция должна работать.

## Статусы

- **WORKS** — проверено сквозным тестом на соответствующем окружении.
- **PARTIAL** — работает только часть цепочки; ограничения перечислены.
- **BLOCKED** — обязательный вход, схема или проверка отсутствует; прогноз/ставка запрещены.
- **NOT VERIFIED** — нет достаточного доказательства работоспособности.

Процент готовности не используется.

## Обязательные release gates

| Gate | Требование | Статус на 2026-12-07 |
|---|---|---|
| Источники 1+1 | Ровно один primary + один независимый control; разные source ID и upstream owner ID; никаких третьих источников как обязательного условия | **BLOCKED** — live view считает два разных owner ID, но не проверяет назначения primary/control |
| Независимость | Зеркала, перепечатки и общая исходная база не считаются независимыми | **BLOCKED** — в live-схеме нет полноценной роли/зависимости источника и QC-контракта |
| Права | Оба источника имеют действующие права для хранения, анализа, построения моделей и публичного вывода в нужном объёме | **BLOCKED** — live-схема использует общий boolean `rights_cleared`; scope-level review отсутствует |
| QC источников | Пройденный, действующий аудит; достаточная выборка; сверенные counts; ноль нерешённых существенных расхождений | **BLOCKED** — таблиц source QC audit и quarantine в live-схеме нет |
| История last 20 | Ровно последние 20 завершённых матчей на сущность, только из проверенной 1+1 истории; без заполнения пропусков | **BLOCKED** — verified score history и verified entity history сейчас пусты |
| Контекст соперника | Сила/форма соперника на дату матча, а не его сегодняшняя оценка | **BLOCKED** — подтверждённая история с таким контекстом не подключена |
| Составы и отсутствие игроков | Подтверждённые составы, травмы/дисквалификации; для хоккея — подтверждённый стартовый вратарь | **BLOCKED** — нет сквозной верифицированной цепочки для всех направлений |
| Модельная калибровка | Независимо проверенный calibration artifact, SHA-256 в server-side allowlist, метрики и достаточная выборка | **BLOCKED** — live allowlist не настроен; operator-supplied metadata не является аудитом |
| EV и риск | Вероятность отдельно от ценности коэффициента; conservative EV; сценарий поражения фаворита | **PARTIAL** — расчётные компоненты существуют, но без verified inputs и calibration не дают права на прогноз |
| Восемь направлений | Одновременный сбор и сравнение NHL, NBA, KHL, football, tennis, American football, volleyball, MLB | **PARTIAL** — восемь research-направлений перечислены; probability-model code есть только для пяти |
| Автоматический прогон | Расписание, фактическое исполнение, запись результата и аудита в постоянное хранилище | **NOT VERIFIED** — найденный восьминаправленный workflow находится в draft-ветке, хранит GitHub Artifact и не пишет результат в Supabase |
| Журнал ставок | Отдельный журнал только явно подтверждённых/размещённых ставок, коэффициентов, статусов и результатов | **BLOCKED** — live `bet_journal`, архив коэффициентов, прогнозов и расчётов результатов пусты |
| Live E2E | Точный deployed commit: источник → 1+1/QC → last20 → вероятность → EV → сценарий фаворит проигрывает → решение → журнал | **NOT VERIFIED** — PR #85 не развёрнут; обновлённый live smoke пока не запускался на production |
| Защита выпуска | Required checks, защищённая production branch, запрет deploy до прохождения release gates | **NOT VERIFIED** — GitHub rulesets не возвращают настроенных правил; статус branch protection требует подтверждения с достаточными правами |

## Подтверждённые факты live Supabase

Проект: `qklegntwetagsgdctrlr`.

| Объект | Количество | Интерпретация |
|---|---:|---|
| Зарегистрированные источники | 108 | Регистрация не означает разрешение на использование |
| Включённые и rights-cleared источники | 4 | Только эти записи проходят текущий базовый фильтр использования |
| Источники с неразрешённым owner mapping | 68 | Не могут считаться независимыми upstream-владельцами |
| Исследовательские наблюдения | 7,223 | Сырые/исследовательские записи |
| История сущностей | 32,778 | Сырая история; не считать verified 1+1 |
| Verified research facts | 294 | Факты событий; не эквивалент last-20 истории |
| `verified_score_history` | 0 | Нет подтверждённой истории результатов для модели |
| `verified_entity_match_history_1plus1` | 0 | Нет подтверждённой 1+1 истории сущностей |
| Сущности с 20+ raw history rows | Есть в нескольких видах спорта | Эти количества не являются проверенным покрытием |

Сырые сущности с 20+ строками в `entity_match_history` (это НЕ verified coverage): NHL — 77; NBA — 107; KHL — 22; FOOTBALL — 110; MLB — 30; NFL — 32; NCAA Football — 26; TENNIS — 0; VOLLEYBALL — 0. Метки NFL и NCAA Football в сырой таблице не означают, что обе категории имеют готовые модели или verified last-20.

Распределение `research_observations.confidence`: `single_source` — 5,930; `corroborated` — 647; `provisional` — 578; `confirmed` — 68. Значение `single_source` не является подтверждением 1+1. Текущий `verified_research_facts` view требует ровно две observation rows, два source ID, два upstream owner ID, два owner key и совпадение значений факта; дополнительно проверяет общий `rights_cleared`, дату/заметку review, owner mapping и HTTPS source URL относительно base URL. Он всё равно не проверяет роли primary/control, scope-level rights или QC audit.

Дополнительно:
- Live-схема не содержит таблиц primary/control assignments, scope-level source-rights reviews, source-QC audits или QC quarantine.
- В live `research_sources` отсутствует поле `source_role`.
- Новый Python provenance contract дополнительно требует `primary_dependency_key` и `control_dependency_key` и отклоняет пару, если dependency keys совпадают или отсутствуют. Ни live schema, ни draft role-aware views этих полей пока не возвращают; требуется отдельная структурированная таблица/связь dependency lineage и включение ключей в verified RPC.
- Draft role-aware history view возвращает `stats` и `lineup_context`, но не даёт подтверждённый `opponent_strength` на дату матча и не возвращает `venue_or_surface`; поэтому tennis surface gate не может пройти, а full-context last-20 для остальных видов спорта также не готов.
- Текущий `verified_entity_match_history_1plus1` проверяет два разных upstream owner ID и совпадение полей, но не проверяет назначение ролей primary/control и QC audit.
- Конкретный пример зависимости: источник Wikipedia для сезона Borussia Mönchengladbach отключён и не rights-cleared; его `verification_basis` прямо указывает, что таблица матчей построчно ссылается на Kicker. Его нельзя считать независимым control для Kicker только из-за отдельного owner ID. Live-схема и draft primary/control assignment framework не имеют полноценного структурированного dependency-group/derivation gate, который автоматически выявляет такую перепечатку.
- 294 `verified_research_facts` не образуют verified last-20 history: `verified_score_history` остаётся пустым.
- Текущий `mfq_read_research_bundle` читает legacy views. Нельзя считать, что наличие новой view или SQL-функции автоматически подключает её к Python adapter.

## Migration reconciliation: обязательный блокер

На live базе зарегистрировано 81 применённое миграционное изменение. В проверенных GitHub-ветках отсутствуют файлы для восьми применённых миграций. Ни одна из проверенных веток не является полной и воспроизводимой миграционной цепочкой.

Отдельная draft-ветка с primary/control и QC framework содержит 70 migration files:
- 34 файла ещё не применены к live базе;
- 45 применённых live migration versions отсутствуют в этой ветке;
- миграции создают role/QC объекты, которых нет в live схеме.

В объединённом наборе шести базовых веток отсутствуют следующие восемь файлов уже применённых live migrations. Затем проверены деревья миграций всех 73 веток репозитория, относящихся к MFQ/match-factor: ни один из этих восьми файлов не найден ни в одной из 73 веток.

| Version | Migration name |
|---|---|
| `20261204233106` | `mfq_verified_score_history_rpc` |
| `20261204234407` | `mfq_reassert_three_owner_verified_views` |
| `20261204234826` | `mfq_restore_two_independent_owner_gate` |
| `20261204234918` | `mfq_register_wikipedia_bundesliga_candidate` |
| `20261204235032` | `mfq_enable_wikipedia_bmg_three_owner_pilot` |
| `20261205153950` | `mfq_tavily_discovery_staging` |
| `20261205155933` | `mfq_align_verified_views_two_owner_threshold` |
| `20261206212330` | `add_single_source_confidence_for_dependency_tolerant_mfq` |

Особенно важно восстановить точный порядок и содержимое миграций, меняющих порог владельцев с трёх на два и обратно. Нельзя восстанавливать их по названиям или предполагать, что более поздняя миграция полностью нейтрализует предыдущую. Все восемь файлов также не найдены в GitHub file history для этих путей на default branch (API вернул пустую историю для каждого пути). Следовательно, их SQL нельзя считать восстановленным из Git; требуется реконструкция по live schema/function definitions и отдельная проверка каждого эффекта.

Важная найденная проблема: draft SQL framework переименовывает `mfq.verified_score_history`, но не обновляет live `mfq_read_research_bundle`, который продолжает ссылаться на старое имя. Также Python adapter не переключён на новые role-aware RPC functions. Применять этот набор миграций как есть нельзя: сначала требуется восстановить единый migration baseline и сквозной read path.

## Изменения в Draft PR #85

Ветка #85 содержит практические fail-closed изменения:

1. Hybrid portfolio не формируется без server-side allowlist калибровочного артефакта и включённого deployment switch.
2. Per-factor primary/control evidence gate и last-20 gate остаются закрытыми, пока серверные проверки не подключены.
3. Общий Python provenance contract требует разные primary/control source IDs и owner IDs, права обоих источников, действующий QC audit, корректную выборку и порог расхождений, ноль unresolved material discrepancies.
4. Read-only adapter и last-20 feature builder отвергают legacy rows без role/QC полей.
5. Сырые history rows остаются диагностикой и не используются для last-20 features.
6. При отсутствии обязательных проверок API возвращает `NO_BET`, пустой портфель, `prediction_eligible=false`, `research_only=true`.
7. Startup probe разделяет доступность RPC и наличие проверенной истории.
8. Status разделяет восемь research directions и пять sports с probability-model code.
9. Live Render smoke ожидает точный deployed commit и проверяет, что синтетический кандидат блокируется.

**Проверки ветки:** GitHub Actions `MFQ service last-20 and rights checks` и `MFQ quantum simulator tests` прошли на head `b8f60537d6e8fa57b77a360d02ec6f01cba70574`. Это подтверждает тесты ветки, не production deployment.

## Порядок дальнейшей разработки

1. Сохранить production freeze; PR #85 не сливать и не развёртывать до устранения миграционного блокера.
2. Восстановить полный список 81 применённой миграции и найти/восстановить восемь отсутствующих файлов; подготовить проверяемый baseline для чистой базы.
3. Собрать primary/control, rights-review, QC-audit и quarantine схему в одну согласованную миграционную последовательность.
4. Обновить bundle RPC/Edge Function так, чтобы они действительно вызывали role-aware verified-history functions и возвращали все обязательные поля. Проверить права и SECURITY DEFINER/INVOKER цепочку.
5. Прогнать миграции на чистой тестовой базе и на копии текущей схемы; проверить rollback/повторный запуск, grants, RLS, triggers и SQL tests.
6. Заполнить роли, права и QC-аудиты только для источников с подтверждённым владельцем и допустимыми правами.
7. Построить verified last-20 по каждой сущности и каждому из восьми направлений; добавить opponent-strength на дату, составы/отсутствия, стартовых вратарей и доступную игровую статистику. Недостающие поля должны блокировать модель, а не заменяться предположениями.
8. Отдельно разработать/калибровать модели для NFL, volleyball и MLB. До этого направления остаются research-only.
9. Независимо проверить calibration artifacts, зарегистрировать их хеши в deployment allowlist и только после этого разрешать probability/EV portfolio gate.
10. Проверить сквозной путь на реальных завершённых и предстоящих событиях: source → role/QC → last20 → features → calibrated probability → fair odds/EV → favorite-loss scenario → NO_BET/portfolio → journal.
11. Включить расписание только после rights/coverage gates; сохранять статусы и аудит в Supabase, а не только в краткоживущие artifacts.
12. Настроить branch protection и required checks; live smoke должен подтвердить именно тот commit, который реально развернут.

## Непереступаемое правило

Если любой обязательный gate не прошёл или не имеет доказательства — **NO_BET**. Нельзя подменять отсутствие данных вероятностью, сырую историю — проверенной, наличие RPC — готовностью данных, успешный CI — production E2E, а draft migration — применённой схемой.


## Addendum — findings after the 18:00 UTC review (2026-12-07)

This addendum supersedes any earlier blanket statement that football has no 20-match verified score history in the research branch, but it does **not** change production readiness.

### New football score-history evidence (PR #88)

PR #88 reports a read-only production query finding 294 exact 1+1 Bundesliga final-score facts, 588 team-perspective rows, and 20 completed 2025/26 matches for each of 18 teams. This is score/result-only historical evidence. It does not establish current 2026/27 form, lineup verification, opponent strength at match date, shots/xG, player metrics, or prediction eligibility. The PR states that production `mfq.verified_score_history` remains empty until its migration is reviewed and applied. Therefore the production last-20 gate remains BLOCKED.

### Additional defect found in PR #88 — role semantics are not enforced

The proposed SQL groups observations by event/fact and requires exactly two rows, two source IDs, two owner IDs and two owner keys. It then identifies OpenFootball and OpenLigaDB through hard-coded owner-key predicates. It does not join an authoritative sport-scoped source-role assignment table or prove exactly one explicit `primary` assignment plus exactly one explicit `control` assignment. Distinct owners are necessary but are not, by themselves, proof of approved roles or independent lineage. The isolated fixture also lacks negative cases for missing role, duplicate primary, duplicate control, same-owner pair and unassigned extra source.

**Required correction before PR #88 can be considered releasable:** use the reviewed role registry (or an equivalent authoritative, versioned role mapping) to select exactly one enabled, rights-cleared primary and exactly one independent control for FOOTBALL; reject missing/duplicate/ambiguous role assignments and owner/dependency collisions. Keep the pair at exactly two sources. Extend the PostgreSQL fixture with the negative cases above. Do not apply this migration to production before the full migration baseline and read path are reconciled.

### Migration reproducibility remains a hard stop

The eight applied migration files listed above remain unrecovered. Do not fabricate replacement SQL from migration names or current schema alone. Obtain the exact applied migration ledger and reconstruct each missing effect from live schema, function definitions, grants, policies and triggers; then compare a clean-database replay with a copy of the current schema. Until that is done, no draft migration chain is safe to apply.

### Status correction

- Football 2025/26 final-score research history: **PARTIAL / research-only** (PR #88 branch evidence; not production-ready).
- Explicit primary/control role enforcement in the proposed bridge: **BLOCKED** pending correction.
- Production verified last-20 and prediction eligibility: **BLOCKED**.
- Production migration/deployment: **FROZEN**.


## Addendum — live migration ledger and RPC/schema reconciliation (2026-12-07, verified)

### Supabase migration ledger

A read-only Supabase migration inventory returned **81 applied versions**. It confirms that all eight versions previously described as missing from the reviewed Git history are present in the live ledger:
- `20261204233106` `mfq_verified_score_history_rpc`
- `20261204234407` `mfq_reassert_three_owner_verified_views`
- `20261204234826` `mfq_restore_two_independent_owner_gate`
- `20261204234918` `mfq_register_wikipedia_bundesliga_candidate`
- `20261204235032` `mfq_enable_wikipedia_bmg_three_owner_pilot`
- `20261205153950` `mfq_tavily_discovery_staging`
- `20261205155933` `mfq_align_verified_views_two_owner_threshold`
- `20261206212330` `add_single_source_confidence_for_dependency_tolerant_mfq`

Six of these eight migration files were recovered verbatim from PR #85's branch: 233106, 234407, 234826, 234918, 235032 and 05153950. The 155933 and 06212330 files remain unrecovered in the reviewed branches. Recovery of six files is not yet a reproducible baseline: their complete ordered sequence, dependencies and live object effects must still be checked. Do not synthesize the remaining two from their names.

The live ledger also shows multiple threshold reversals (three-owner enforcement, two-owner restoration, later one-primary-plus-one-control policy). Treat the live database as the current-state reference, not as proof that any one branch's migration chain can safely recreate it.

### Live schema and read-path findings

Read-only catalog inspection confirmed:
- `mfq.verified_entity_match_history` currently enforces exactly two rows, two source IDs and two upstream owners, and returns owner keys; it does not return explicit Primary/Control assignments or QC audit fields.
- `mfq.verified_entity_match_history_1plus1` returns the two source IDs and two owner IDs, but has no Primary/Control role fields and no current QC audit fields.
- `mfq.verified_score_history` currently projects from that legacy 1+1 view and likewise lacks role/QC fields.
- `public.mfq_read_research_bundle` still serializes the legacy views. `public.mfq_verified_history` still returns the legacy service-role result shape; neither function provides the role/dependency/QC contract expected by the Python reader.
- The Python reader correctly calls `validate_primary_control_qc` and fails closed when these fields are missing. Thus the current mismatch blocks verified-history ingestion rather than silently promoting legacy rows. Do not weaken the Python contract to make legacy data pass.

### Required next implementation

1. Recover the remaining two migration files from an authoritative source (deployment artifacts, original commits, or exact migration SQL); otherwise reconstruct their effects from live catalog definitions and record them as a new baseline, never by pretending to recover original SQL.
2. Add a sport-scoped, explicit source-role registry and a QC audit relation with no default role assignments. Empty/unreviewed registry means zero verified rows.
3. Build role-aware verified views that require exactly one enabled, rights-cleared Primary and exactly one independent enabled, rights-cleared Control, distinct source IDs, upstream owner IDs and dependency lineage, plus a current passing QC audit with zero unresolved material discrepancies.
4. Add a dedicated server-only RPC returning the exact fields consumed by `provenance_contract.py`; keep the existing legacy RPC research-only and do not silently change its return contract.
5. Update the Python adapter to call the role-aware RPC only after it exists in the migration baseline. Missing RPC, missing role/QC fields, empty verified history or any mismatch must remain a hard NO_BET / research-only state.
6. Reconcile and replay the full migration sequence on an isolated clean database and a schema clone before any production change.

Production remains frozen. No migration or deployment was applied as part of this inspection.


## Addendum — post-fix verification (2026-12-07)

### Live row counts (read-only Supabase queries)

- Applied migration ledger: **81**.
- `mfq.research_sources`: **108** rows.
- `mfq.tavily_discovery_candidates`: **62** rows (discovery candidates only; not verified facts).
- `mfq.verified_research_facts`: **294** rows.
- `mfq.verified_entity_match_history`: **0** rows.
- `mfq.verified_entity_match_history_1plus1`: **0** rows.
- `mfq.verified_score_history`: **0** rows.

The 294 fact-level rows do not constitute verified team/player match history and do not satisfy last-20. The verified entity/score history views are empty in production.

### PR #86 — exact pair semantics

The RPC reader now requires exactly two unique source IDs, two unique upstream-owner IDs, two owner-registry keys and two source names, plus exactly one reviewed Primary and one reviewed Control. It rejects a third source rather than normalizing it away. The versioned source-role registry currently contains only the reviewed FOOTBALL pair; other sports intentionally fail closed until their own pair is reviewed. Service/last-20 and quantum simulator CI both pass at head `53ae2fbbfc2af4a9d093bbad73540827b51eabc3` (see branch head before merge; verify current SHA at review time).

### PR #87 — role + QC enforcement at the application boundary

The reader now cross-checks the exact source-role registry against the returned primary/control fields and validates current rights, distinct dependency keys, QC audit identity/policy, non-expired passing status, sample reconciliation, discrepancy threshold and zero unresolved material discrepancies. The feature builder also rejects rows without that contract. Integrated tests cover missing/expired QC and role mismatch. Service/last-20 and quantum simulator CI both pass at head `187d137ba19b1e369140f6210f237b34d3c0e46d`.

The live Supabase views/RPC still do not emit the required Primary/Control + dependency + QC fields. This is intentionally a fail-closed mismatch: current live verified history is empty, so no production rows become model-eligible. Do not weaken the Python contract to accept the legacy view.

### PR #88 — score-only research bridge separated from model-verified history

The proposed football bridge now creates `mfq.research_score_history_1plus1`, not `mfq.verified_score_history`. It therefore cannot promote score-only rows without QC into the model-verified history path. The isolated PostgreSQL 16 fixture includes a sentinel verified-history object and asserts it remains empty; negative cases reject duplicate Primary observations, an unregistered purported Control and a missing Control. SQL migration test and quantum simulator CI pass at head `4a9d166e08c6cd79e25294432de58af7626c8c17`.

### Remaining blockers

- Six of the eight missing applied migration files are available in PR #85; the files for versions `20261205155933` and `20261206212330` remain unrecovered. The live schema contains no object named `single_source_confidence`; the exact effect of the latter migration is therefore not established from current catalog inspection.
- No production source-role assignment table or QC audit table exists in the inspected `mfq` schema. The Python gate is ready to reject missing fields, but a database-side role/QC registry and a dedicated role-aware server-only RPC are still required.
- The PR #88 research-only projection is not deployed; production `verified_score_history` remains empty.
- No production migration, merge or deployment was performed during this work.

Production stays frozen. A green isolated CI run proves only the tested branch/fixture, not that the live database is migration-reproducible or prediction-ready.


### Source enablement and rights coverage (live, read-only)

- `mfq.research_sources`: 108 registered candidates, only **4 enabled**, **7 rights-cleared**, **40 owner-mapped**.
- `mfq.research_observations`: 7,223 raw observations.
- `mfq.entity_match_history`: 32,778 raw entity-history rows.
- The four enabled sources are three football feeds and one MLB archive:
  - OpenFootball main football results — enabled/rights-cleared.
  - OpenLigaDB football results — enabled/rights-cleared, distinct owner from OpenFootball.
  - OpenFootball England 2025/26 — enabled/rights-cleared, but the same upstream owner as the main OpenFootball feed; it is not an independent Control.
  - Retrosheet MLB historical archive — enabled/rights-cleared, but no second approved MLB owner is currently enabled.
- AcesAPI is rights-cleared but disabled and has no mapped upstream owner. CollegeFootballData and the volleyball dataset are rights-cleared but disabled. No enabled NHL, NBA or KHL source appeared in the live enabled-source inventory.

Therefore the only currently enabled distinct-owner source pair found is the designated football OpenFootball + OpenLigaDB pair. The extra OpenFootball England feed must never be counted as a second owner. MLB remains blocked for lack of a second independent Control; tennis, NFL/NCAA, volleyball, NHL, NBA and KHL remain blocked pending source-owner, role and rights review. Do not enable sources merely to increase coverage.


### Recheck of the anonymous read path (read-only security inspection)

The live database does grant `anon` USAGE on schema `mfq` and SELECT on four raw research tables (`entity_match_history`, `research_observations`, `research_sources`, `source_owner_registry`) plus three 1+1/verified views. This is not an unrestricted public read in the current schema:
- All four raw tables have RLS enabled and their sole anon SELECT policy calls `mfq.mfq_archive_request_authorized()`.
- The three anon-readable views have `security_invoker=true`, so underlying RLS remains in force.
- `mfq.archive_ingest_keys` has no anon SELECT privilege.
- `mfq.mfq_archive_request_authorized()` is SECURITY DEFINER with an empty search_path, compares the request header's SHA-256 digest against the stored hash, and a direct no-header probe returned `false`.
- `authenticated` has neither schema USAGE nor SELECT/EXECUTE access to these research objects.

This is an intentional server-held bearer-key access path, not a confirmed RLS bypass. Keep `MFQ_ARCHIVE_KEY` server-side only; never return it in API payloads, logs or client configuration. Continue to treat compromise of that key as broad access to raw research rows. No privilege changes were made.


### Render production smoke and provider-gate review (read-only)

- Workspace contains one project workspace; the Match-Factor service is `mfq-quantum-lab` (`srv-dc83i168bjmc73dbimf0`), connected to `78-dotcom/AI-HUB` branch `mfq-quantum-lab-service`, auto-deploy enabled, not suspended, Free plan, Frankfurt region.
- Latest live deploy at inspection: commit `b69a28020f956952ac451698d121f7010edd5185`, deploy `dep-dcb9ca3tqb8s738uso60`, status `live`, completed 2026-12-07 11:20 UTC. No deployment was triggered during this audit.
- Logs after that deploy show successful application startup, `HEAD /` and `GET /` HTTP 200, and no error-level log entries after 11:20 UTC.
- Latest eight-direction protected-RPC smoke returned `ok=true` for all eight directions and `prediction_eligible=false` for every direction. It returned football-only raw history (1,091 observations; 7,206 entity-history rows), one MLB observation and zero rows for NHL, NBA, KHL, tennis, American football, and volleyball. Verified score/entity history counts were zero for all eight.
- The service environment-variable name inventory contains `MFQ_ARCHIVE_KEY`, `MFQ_ARCHIVE_URL`, `SPORTS_LEADER_MCP_URL`, `SUPABASE_PUBLISHABLE_KEY` and `SUPABASE_URL`; it does not contain the SportsLeader/ESPN or NHL/NBA rights-enable flags. Values were not retrieved. This keeps those provider calls blocked by the application gate.
- The previously logged SportsLeader MCP protocol error predates the latest live deploy and the current absence of rights-enable flags. It is historical, not an observed current failure; do not enable the provider to retest it without written rights clearance.
- Render metrics returned no datapoints during this read-only check, so CPU/memory/latency health cannot be concluded from metrics. The data service `match-factor-sports-data` is live on its separate repository and returned no error-level logs in the inspected range.

The production service is live but research-only. The latest smoke confirms transport availability, not verified history coverage or prediction readiness.


### Raw entity-history inventory by sport and source owner

Read-only grouping of all 32,778 `mfq.entity_match_history` rows by sport/source shows the full reason the raw archive cannot be treated as verified history:

| Direction | Raw rows | Source/owner finding | Current eligibility |
|---|---:|---|---|
| Football | 7,248 | OpenFootball: 7,206 enabled/rights-cleared rows. LiveScores: 42 disabled/unlicensed. OpenLigaDB is the distinct Control in the verified-facts bridge, not an entity-history feed in this table. | Only OpenFootball + OpenLigaDB final-score facts can form the current 1+1 research pair; full team-history still lacks QC. |
| KHL | 835 | KHL Webcaster and KHL.ru share the same upstream owner; Silasporta has no owner mapping. All disabled/unlicensed. | Blocked; no independent enabled pair. |
| MLB | 1,528 | Sportsleader and MLB Official Stats are disabled/unlicensed; Retrosheet is enabled but has no entity-history rows. | Blocked; no enabled independent pair with usable history. |
| NBA | 9,679 | Sportsleader MCP and NBA.com Stats are both disabled/unlicensed. | Blocked pending written rights review and source-role/QC approval. |
| American football (NFL/NCAA) | 2,190 | NFL and NCAA are separate competition scopes; Sportsleader, NFL Official Schedule and NCAA.com are disabled/unlicensed. | Both sub-scopes blocked pending written rights review and source-role/QC approval. |
| NHL | 11,236 | Sportsleader Data Releases and Sportsleader MCP share the same upstream owner; NHL.com Stats is disabled/unlicensed; PlayerWON has no owner mapping. | Blocked; no enabled independent pair. |
| Tennis | 10 | TennisExplorer and AcesAPI are disabled and have no owner mapping. | Blocked; no independent pair. |
| Volleyball | 52 | Volleyball.it is disabled and has no owner mapping. | Blocked; no independent pair. |

The row totals sum to 32,778. Source count or apparent domain count is not independence: KHL Webcaster/KHL.ru and the two NHL Sportsleader feeds share owner IDs and cannot be counted as separate owners. NBA.com remains in the source inventory but is not eligible for collection until rights are cleared. No source was enabled or reclassified during this audit.


### Supabase advisor review (2026-12-07)

- Security advisor: 17 `rls_enabled_no_policy` INFO findings; no ERROR/WARN findings were returned. The MFQ tables in this set (`archive_ingest_keys`, `bet_journal`, `model_policies`, `odds_snapshots`, `openligadb_match_staging`, `predictions`, `settlements`, `tavily_discovery_candidates`) have RLS enabled, no anon/authenticated table privileges, and service-role-only grants where required. This is intentional deny-by-default behavior; do not add permissive policies just to silence the INFO lints.
- The same no-policy pattern exists on AI-HUB's private service-role tables. No anon/authenticated access was found in the ACL check. Migration-internal tables with no service-role grants remain owner-only.
- Performance advisor: six unused-index INFO findings. They are not a correctness issue and should not be dropped without workload evidence.
- Health advisor: no lints returned.

No database permissions, policies, indexes or schema were changed during this advisor review.


### OpenLigaDB licence/API terms cross-check

The official OpenLigaDB licence page confirms that the dataset is ODbL 1.0 and permits commercial use, including paid products, subject to attribution, share-alike when redistributing a modified database, and no technical restrictions that defeat ODbL rights. It explicitly excludes team crests/logos and externally hosted images. It also confirms that data is user-entered, not imported from third-party databases, with no editorial review or accuracy/completeness/timeliness warranty.

The separate API Terms of Use describe the service as aimed at hobby and specialist applications and require fair-use behavior: use `getlastchangedate` for cheap polling, no more than one request every 30–60 seconds per league during live matches, central caching for larger audiences, jitter, and exponential backoff on 429/5xx. They ask for a meaningful User-Agent with application name and contact details. Access is currently free and unauthenticated, but may later require registration/quotas. For a larger public/commercial rollout, the project should notify/contact the operator and document that contact; this is an API-access/availability check separate from ODbL data rights.

Official references checked:
- https://www.openligadb.de/en/license
- https://www.openligadb.de/en/terms-of-use
- https://api.openligadb.de/index.html

The current source registry records ODbL commercial-use rights and fair-use limitations. Do not treat the absence of an API key as unlimited throughput or guaranteed service availability. The current repository's general `data_ingest.py` has a generic User-Agent without contact details but does not implement an OpenLigaDB collector; any future OpenLigaDB adapter must set the requested contact-bearing User-Agent and central cache/rate-limit behavior before live use.


### Raw observation provenance and collector gap

The 7,223 live raw observations are heavily skewed toward unapproved candidates:
- UW-Madison 2019 women's volleyball dataset: 5,178 observations, source disabled, no upstream owner mapped. It is a historical single-source dataset, not current 2026/27 volleyball coverage.
- OpenFootball main dataset: 415 observations across 294 canonical events; enabled, rights-cleared, owner mapped.
- OpenLigaDB: 295 observations across 295 canonical events; enabled, rights-cleared, independently owner-mapped.
- OpenFootball England 2025/26: 381 observations, enabled/rights-cleared, but same upstream owner as OpenFootball main.
- The remaining 954 observations are spread across disabled/unlicensed or owner-incomplete candidates; they are research candidates only and must not enter verified history.

The dedicated `mfq.openligadb_match_staging` table currently has zero rows. The reviewed `research/match-factor-quantum/data_ingest.py` does not implement an OpenLigaDB collector; its generic User-Agent also lacks the contact detail requested by OpenLigaDB's API terms. Thus the current 295 OpenLigaDB observations exist in Supabase, but a reproducible, version-controlled API collection path was not found in the reviewed ingestion module. This is a pipeline reproducibility gap, not a reason to discard already licensed ODbL observations. A future collector must implement the provider's last-change polling, central cache, fair-use request spacing/jitter, 429/5xx backoff and contact-bearing User-Agent, then persist raw payload hashes and exact retrieval timestamps to staging before fact verification.


### Football freshness and feature-depth blocker

The enabled OpenFootball team-history source currently spans 2024-08-15 through **2026-09-20**. At the 2026-12-07 audit date, the current 2026/27 season history is therefore stale by roughly eleven weeks. Its own source limitations explicitly state that the current-season files stop at 2026-09-20 and provide final/halftime scores only—not xG, shots, lineups, player statistics, injuries or event-level tracking.

The 294 OpenFootball + OpenLigaDB 1+1 facts used by PR #88 are final-score facts only. They are useful for historical score diagnostics, but they do not satisfy the user's full last-10/last-20 requirements (opponent strength at match date, lineup/injury context, goalie status, shots/chances, special teams, player-level form and schedule/fatigue). The model must remain prediction-ineligible until current-season history and the required feature fields are independently sourced, rights-cleared, QC-audited and point-in-time validated.


### Quarantined raw-data volume and retention risk

A direct source-status join confirms the application-side rights gate excludes the following rows:
- `research_observations`: 7,223 total; 1,092 from enabled + rights-cleared + owner-mapped sources; **6,131 quarantined**. Of these, 952 are from sources both disabled and rights-uncleared; 5,178 are from the disabled UW-Madison 2019 volleyball dataset (rights-cleared but no owner mapping); one is from disabled AcesAPI (rights-cleared but no owner mapping).
- `entity_match_history`: 32,778 total; 7,206 from enabled + rights-cleared + owner-mapped OpenFootball; **25,572 quarantined** from disabled and rights-uncleared sources.

The protected research RPC filters these rows out, so they are not eligible for model features or backtests. However, the rows remain persisted in Supabase. This is a separate data-retention/licence review item: determine whether each disabled/uncleared dataset may be retained even in quarantine. Do not read/use them for analysis, and do not bulk-delete them without an approved retention decision and backup/recovery plan.


### Archive bearer-key scope and rotation risk

The live `render-mfq` archive key is enabled and was last used at 2026-12-07 11:19:56 UTC. Its table has only `key_name`, `secret_sha256`, `enabled`, `created_at_utc` and `last_used_at_utc`; there is no expiry, scope or automatic rotation field. The key is stored hashed in Supabase and its raw value was not retrieved.

The anon SELECT RLS policies on `research_sources`, `source_owner_registry`, `research_observations` and `entity_match_history` currently check only `mfq_archive_request_authorized()`. They do not independently filter source rights/enabled status. The protected bundle RPC applies its own source filters, but anyone who obtains the long-lived archive bearer key can query the raw tables directly and read quarantined/unlicensed rows.

No unauthorised access was observed, and the key is not exposed in the client or logs inspected. Nevertheless, the key currently has broad raw-archive read scope and no expiry. High-priority hardening for a future reviewed migration: add key expiry/rotation and scope; split eligible-data reads from quarantine/admin reads; make anon RLS on the public research path enforce enabled + rights-cleared + owner-mapped sources, while retaining service-role-only access for quarantine review. Do not change the live policy or rotate the key during this frozen audit without a coordinated deployment and rollback plan.


### Full live-ledger vs branch-file reconciliation

A corrected version-prefix comparison of the **81 live applied migration versions** against actual GitHub migration filenames shows that no reviewed branch is a complete, replayable baseline:

| Branch | SQL files in branch | Live versions missing from branch | Branch files not applied live | Versions in common |
|---|---:|---:|---:|---:|
| Render production branch `mfq-quantum-lab-service` | 9 | **77** | 5 | 4 |
| PR #87 base `mfq/review-production-1plus1-sync-2026-12-07` | 9 | **77** | 5 | 4 |
| `mfq/primary-control-policy-2026-12-06` | 70 | **45** | 34 | 36 |
| `mfq/field-lineage-evidence-table-2026-12-06` | 75 | **45** | 39 | 36 |
| PR #85 audit branch `mfq/revision-hard-gates-2026-12-07` | 15 | **71** | 5 | 10 |
| Default branch `main` | 5 | not a baseline | not a baseline | not a baseline |

The 70-file branch is the branch previously identified as having 34 unapplied branch files and 45 missing live versions. The 75-file branch has the same 45 missing live versions and 39 unapplied files. The Render production branch and PR #87 base are substantially worse: each contains only four versions that match the 81-version live ledger.

The six recovered files in PR #85 improve recovery of specific historical migrations, but do not change the fact that its 15-file directory is missing 71 live versions. The two unrecovered versions (155933 and 06212330) remain missing, and 37 other live versions are also absent from the 70-file branch.

**Release consequence:** no branch may be used for `supabase db push`, reset/replay, or migration deployment. A correct recovery requires an ordered 81-version manifest, exact SQL recovery where possible, schema/ACL/trigger/function snapshots for every unrecovered migration, and a clean isolated replay proving equivalence to live. Do not copy all files from the 70/75-file branches: their 34/39 unapplied migrations are not in the live ledger and may contain superseded or conflicting state.


### Observable effects of the two still-unrecovered migration versions

- `20261205155933_mfq_align_verified_views_two_owner_threshold`: the current live definitions of `mfq.verified_research_facts`, `mfq.verified_entity_match_history` and `mfq.verified_entity_match_history_1plus1` enforce a two-source/two-owner threshold (the 1+1 view also exposes exact source and owner IDs). This is consistent with the migration name, but later migrations have further changed those definitions; it does not recover the original SQL.
- `20261206212330_add_single_source_confidence_for_dependency_tolerant_mfq`: the live `mfq.research_observations_confidence_check` currently permits `confirmed`, `corroborated`, `single_source`, `provisional` and `unverified`; `entity_match_history_quality_status_check` also permits `single_source`. There is no live column or object literally named `single_source_confidence`. The current check constraints are observable effects, not proof of the missing migration's exact SQL.

Keep both versions marked as unrecovered until the original SQL is obtained or a documented current-state baseline is built from catalog snapshots.


### Critical hybrid probability gate defect and draft correction

A direct read of the exact Render-deployed commit `b69a28020f956952ac451698d121f7010edd5185` confirmed that its public `/api/hybrid/analyze` route treats the mere presence of client-supplied `probability_provenance` metadata as a READY probability gate. The route does not verify a server-approved calibration artifact, does not verify that the supplied probability was produced by that artifact, and has no authentication/signature requirement. A caller could therefore submit an arbitrary probability plus plausible metadata and receive `ANALYZED` if the other client-supplied evidence fields are populated. This is not a live-betting connection, but it makes the portfolio API output untrusted.

PR #87 contains a draft correction:
- server-side calibration allowlist keyed by sport/market/model version, empty by default;
- `MFQ_CALIBRATION_DEPLOYMENT_ENABLED` defaults false;
- HMAC-signed inference snapshots are required, with `MFQ_INFERENCE_SIGNING_SECRET` minimum length 32 and no public signing endpoint;
- the signature binds candidate ID, event/market/selection, odds, probability/uncertainty, calibration metadata, six-factor scores, upset scenario, evidence references, variance and correlations, so clients cannot edit those inputs after signing;
- API status reports the calibration switch, approved-artifact count and signing-secret readiness;
- tests cover client-only metadata, disabled switch, missing registry, missing signing secret, missing signature, artifact mismatch, wrong market and tampering with probability/evidence.

The live Render service does not currently have `MFQ_CALIBRATION_DEPLOYMENT_ENABLED` or `MFQ_INFERENCE_SIGNING_SECRET`; the in-code allowlist is empty. The correction is on an unmerged draft branch and has **not** been deployed. Until it is reviewed and released, treat all `/api/hybrid/analyze` outputs from the live service as untrusted and do not use them as betting selections. Do not deploy this patch until its CI passes and the release/migration baseline blockers are resolved.


PR #87 latest verified head `187d137ba19b1e369140f6210f237b34d3c0e46d` now passes both the service/last-20 workflow and the full quantum/API test suite. This includes the new signed-inference tamper tests and API-level signed-candidate test. The branch remains Draft and has not been merged or deployed.


PR #88 has been synchronized against the latest PR #87 base `187d137ba19b1e369140f6210f237b34d3c0e46d`. Latest head `4a9d166e08c6cd79e25294432de58af7626c8c17` passes SQL/Python role-registry sync, isolated PostgreSQL 16 migration fixture and full quantum/API CI. It remains Draft; production schema and Render were not changed.
