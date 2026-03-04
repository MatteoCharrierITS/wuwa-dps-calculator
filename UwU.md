# WuWa DPS Simulator — Piano operativo (stato attuale + prossimi step)
_Data: 2026-02-26 — Obiettivo: riprendere domani senza perdere il filo._

## 0) Stato attuale: cosa funziona già ✅
Hai un runtime ECS/event-driven funzionante e testato:

- **World**: entity + component store + event bus + current_time_ms + destroy queue
- **EventBus**: indicizzato per tipo, `iter_events()` con **snapshot**, `clear()` a fine tick
- **Timeline**: **heap** deterministica `(timestamp_ms, insertion_counter, event)`
- **Scheduler**: inserisce eventi futuri nella Timeline con controlli (no past)
- **Simulator**: “1 evento timeline = 1 tick”, chiama systems in ordine, poi `world.end_tick()`

Testato con Ping/Pong:
- `emit()` propaga nel tick (tra systems, in ordine)
- `schedule_*()` crea tick futuri (timeline)

---

## 1) Regole mentali (IMPORTANTI)
### Tempo
- **1 ms = 1 unit** (timestamp int in ms)
- Il tempo **salta**: 0 → 350 → 600 → …

### Eventi
- `world.emit(event)` = evento **transiente** (vale SOLO nel tick corrente, per propagazione tra systems)
- `world.schedule_at/in(event)` = evento **futuro** (entra nella Timeline, genera nuovi tick)

### Systems
- I systems **non si chiamano tra loro**.
- I systems leggono eventi dal bus: `for e in world.events(EventType): ...`
- Il simulator fa:
  1) pop evento timeline
  2) set time
  3) emit nel bus
  4) run systems in ordine
  5) end_tick (clear events + destroy deferred)

---

## 2) Cosa tenere stabile (architettura corretta)
### Strati
- **Rotation / Input layer** → genera `ActionRequestEvent` in timeline
- **ActionSystem** → valida e traduce intent → eventi futuri (HitEvent ecc)
- **DamageSystem** → calcola danno e applica effetti, emette eventi di output
- **Log/UI systems** → leggono output e registrano

---

## 3) Vertical slice attuale (mini combat loop) ✅
### Eventi minimi usati
- `ActionRequestEvent(actor, action_type="basic")`
- `HitEvent(actor, target, mv, damage_type="basic")`
- `DamageDealtEvent(actor, target, amount, damage_type)`

### Componenti minimi usati
- `StatsComponent(atk)`
- `TargetComponent(target_entity_id)`
- `ActionLockComponent(locked_until_ms)`
- `HealthComponent(hp)` (opzionale ma utile)

### Systems minimi usati (ordine)
1) **ActionSystem**
2) **DamageSystem**
3) **DamageLogSystem**

Output atteso: un log di danno quando arriva l’HitEvent.

---

## 4) Cose da verificare domani (sanity checks)
### Simulator
- `step()` deve processare **esattamente 1 evento** (contatore max_events ok)
- `run_until(end_time_ms)` deve fermarsi prima del prossimo evento > end_time_ms

### World schedule wrappers
Assicurati che:
- `World.schedule_at(event, time_ms)` passi anche `world.current_time_ms` allo scheduler (se scheduler lo richiede)
- `World.schedule_in(event, delay_ms)` idem

Se i wrapper sono corretti, puoi seedare la timeline con:
- `world.schedule_at(ActionRequestEvent(...), 0)`

---

## 5) Piano operativo: prossimi step (ordine consigliato)

### STEP A — Stabilizza l’API di scheduling (5 minuti)
Scegli una sola via “ufficiale”:
- Systems chiamano `world.schedule_at/in(...)` (wrapper)  
e non direttamente `scheduler.schedule_*` a mano.

> Obiettivo: nei systems non passare current_time manualmente.

---

### STEP B — Formalizza i “core events” (30–60 minuti)
Crea i file eventi in `engine/events/`:
- `action_events.py`:
  - `ActionRequestEvent(actor, action_type, params?)`
- `combat_events.py`:
  - `HitEvent(actor, target, mv, damage_type, tags?)`
  - `DamageDealtEvent(actor, target, amount, damage_type, hit_index?, stage?)`

**Nota**: per ora tags, hit_index, stage possono essere opzionali.

---

### STEP C — Components folder (30–60 minuti)
Crea `engine/components/` con dataclass semplici:
- `stats.py`: `StatsComponent(atk, ...)`
- `health.py`: `HealthComponent(hp)`
- `target.py`: `TargetComponent(target_entity_id)`
- `action_lock.py`: `ActionLockComponent(locked_until_ms)`
- (opzionale) `combo.py`: `BasicComboStateComponent(stage, expires_at_ms)` (lo aggiungi più avanti)

Regola: component = solo dati, zero logica.

---

### STEP D — Portare ActionSystem a “data-driven” (1–2 ore)
Ora ActionSystem ha valori hardcoded (duration/hitframe/mv).
Domani obiettivo:
- spostare duration/hitframe/mv in una struttura “action config” (anche temporanea, non serve JSON subito).

Esempio concettuale:
- `BASIC_DURATION_MS = ...`
- `BASIC_HITFRAME_MS = ...`
- `BASIC_MV = ...`

Poi (più avanti) questo diventa `game_data`.

---

### STEP E — Multi-hit basic (2–3 ore)
Per gestire “basic con 4 hit vs 5 hit”:

1) In config/dati definisci una lista di hit:
   - `hits = [(offset_ms, mv), ...]`
2) ActionSystem, quando riceve basic:
   - applica lock
   - schedula **N HitEvent**:
     - `world.schedule_at(HitEvent(..., mv=...), now + offset_ms)`
3) Aggiungi in HitEvent:
   - `hit_index` (1..N) e opzionalmente `stage`

Questo ti consente log separato per ogni colpo.

---

### STEP F — Basic combo stage (opzionale, dopo multi-hit)
Aggiungi `BasicComboStateComponent(stage, expires_at_ms)`:

- Se `now > expires_at_ms` → stage = 1
- Altrimenti stage += 1 (cap)
- Imposta `expires_at_ms = now + combo_window_ms`

Poi ActionSystem sceglie i dati della stage corrispondente:
- stage1 hits list
- stage2 hits list
- ...

---

### STEP G — DamageResolver isolato (quando inizi buffs/crit/res)
Prima di aggiungere buff/res/crit:
- estrai calcolo danno in `combat/damage_resolver.py`
- DamageSystem fa solo:
  - leggere HitEvent
  - chiamare resolver
  - applicare HP
  - emit DamageDealtEvent

Questo ti evita di riscrivere DamageSystem quando la matematica cresce.

---

## 6) Dove mettere il “main” / runner domani
Crea un runner in `tools/` (es. `tools/test_basic_attack.py`) che:
1) build World + entities + components
2) build Simulator + systems
3) seed timeline con `ActionRequestEvent @ t=0`
4) `sim.run_until(1000)`
5) stampa log danni

Questo sarà la tua base per:
- unit tests
- debug veloce
- benchmark

---

## 7) Checklist di fine giornata (quando chiudi domani)
- [ ] step() processa 1 evento
- [ ] run_until ferma correttamente
- [ ] multi-hit basic schedula N HitEvent
- [ ] log mostra hit_index e timestamp corretti
- [ ] niente hack “+1ms” per staging (usa hit offsets reali)

---

## 8) Note personali / promemoria rapido
- Timeline = “quando”
- EventBus = “cosa sta succedendo ora” (tick)
- Scheduler = polizia del tempo (no past)
- Simulator = regista (ordine systems + end_tick)
- Ac hit → numero (poi resolver)
tionSystem = intent → eventi futuri (HitEvent)
- DamageSystem =
---

## 9) Prossimo obiettivo concreto
Domani: **Basic multi-hit data-driven** + log corretto.

Output ideale:
- `[t=120ms] DMG ... hit=1`
- `[t=180ms] DMG ... hit=2`
- `[t=240ms] DMG ... hit=3`
- `[t=310ms] DMG ... hit=4`

Con due personaggi diversi:
- uno genera 4 HitEvent
- uno genera 5 HitEvent
senza cambiare DamageSystem.