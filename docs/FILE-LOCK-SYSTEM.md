# File Lock System - Multi-User Koordinering

> **LÆSES FØR** upload/download operationer til serveren.
> Forhindrer at flere brugere overskriver hinandens arbejde.

## Quick Reference

```bash
# Tjek status FØR du starter arbejde
~/path/.file-locks/status.sh

# Lås fil NÅR du starter
~/path/.file-locks/lock.sh "/full/path/to/file.php" "$USER" "session-id" "Beskrivelse af arbejde" 60 locked

# Frigiv NÅR du er færdig
~/path/.file-locks/unlock.sh "/full/path/to/file.php"
```

---

## Workflow

### 1. FØR du starter arbejde på en fil

```
TJEK FØRST: ~/path/.file-locks/status.sh
```

Hvis filen er låst af en anden:
- **STOP** - Kontakt den anden bruger
- Eller vent til låsen udløber
- Eller brug `--force` (kun i nødstilfælde)

### 2. NÅR du starter arbejde

```bash
# Lås filen med dit brugernavn og en beskrivelse
~/path/.file-locks/lock.sh \
  "/var/www/site/wp-content/themes/child/functions.php" \
  "dit-navn" \
  "session-123" \
  "Fixing cart calculation bug" \
  60 \
  locked
```

**Parametre:**
| # | Parameter | Beskrivelse | Eksempel |
|---|-----------|-------------|----------|
| 1 | file_path | Fuld sti til filen | `/var/www/.../file.php` |
| 2 | user | Dit brugernavn | `thepi` |
| 3 | session | Unik session ID | `claude-abc123` |
| 4 | task | Hvad du arbejder på | `"Fixing cart bug"` |
| 5 | ttl | Minutter før udløb | `60` |
| 6 | level | Lock niveau | `locked` |

### 3. NÅR du er færdig

```bash
# Frigiv låsen
~/path/.file-locks/unlock.sh "/var/www/.../file.php" "dit-navn"
```

---

## Lock Niveauer

| Niveau | Opførsel | Brug til |
|--------|----------|----------|
| `caution` | Advarsel, tillader override | Normale arbejdsfiler |
| `locked` | **BLOKERER** upload | Aktiv udvikling (standard) |
| `critical` | BLOKERER + kræver bekræftelse | Config, .htaccess |

---

## Kommandoer

### Status - Se alle låse
```bash
# Alle låse
~/path/.file-locks/status.sh

# Specifik fil
~/path/.file-locks/status.sh "/path/to/file.php"
```

**Output eksempel:**
```
=== CURRENT FILE LOCKS (2) ===
LOCKED: /var/www/.../functions.php
  User: thepi
  Task: Fixing cart calculation
  Expires: 2026-01-17T12:30:00Z

CAUTION: /var/www/.../style.css
  User: other-user
  Task: Updating colors
  Expires: 2026-01-17T11:45:00Z
```

### Lock - Lås en fil
```bash
~/path/.file-locks/lock.sh \
  "/full/path/to/file.php" \
  "username" \
  "session-id" \
  "Task description" \
  60 \
  locked
```

### Unlock - Frigiv lås
```bash
# Din egen lås
~/path/.file-locks/unlock.sh "/path/to/file.php" "dit-navn"

# Andres lås (FARLIGT - kun i nødstilfælde)
~/path/.file-locks/unlock.sh "/path/to/file.php" "" --force
```

### Cleanup - Fjern udløbne låse
```bash
~/path/.file-locks/cleanup.sh
```

---

## Kode-Sektion Låsning (Permanent)

For **delte filer** som `functions.php` hvor flere projekter tilføjer kode,
kan du låse **specifikke kode-sektioner** permanent.

### Marker Format

```php
// ═══════════════════════════════════════════════════════════════
// LOCKED: Cart Project v1.0 | thepi | 2026-01-17
// DO NOT MODIFY - Project completed
// ═══════════════════════════════════════════════════════════════
function cart_enqueue_scripts() {
    wp_enqueue_script('cart-js', get_template_directory_uri() . '/js/cart.js');
}

function cart_calculate_total($items) {
    $total = 0;
    foreach ($items as $item) {
        $total += $item['price'] * $item['quantity'];
    }
    return $total;
}
// ═══════════════════════════════════════════════════════════════
// END LOCKED: Cart Project
// ═══════════════════════════════════════════════════════════════

// ↓↓↓ NY KODE KAN TILFØJES HER ↓↓↓
function new_feature() {
    // Denne kode kan frit ændres
}
```

### Understøttede Sprog

| Sprog | Start marker | Slut marker |
|-------|-------------|-------------|
| PHP/JS | `// LOCKED: ...` | `// END LOCKED` |
| Python/Bash | `# LOCKED: ...` | `# END LOCKED` |
| CSS | `/* LOCKED: ... */` | `/* END LOCKED */` |
| HTML | `<!-- LOCKED: ... -->` | `<!-- END LOCKED -->` |

### Sådan Låser Du Kode

Når et projekt er **færdigt**, sig til Claude:

> "Lås denne kode-sektion i functions.php - projektet er færdigt"

Claude tilføjer markørerne omkring din kode.

### Automatisk Beskyttelse

Hooks beskytter låst kode på to måder:

1. **Lokal Edit/Write** → Blokeres hvis du forsøger at ændre låst sektion
2. **Deploy til server** → Blokeres hvis upload ville fjerne/ændre låst kode

### Eksempel: Blokeret Upload

```
=================================================================
  BLOCKED: UPLOAD WOULD MODIFY LOCKED CODE SECTION
=================================================================
  Server-filen har låste kode-sektioner!

  Låst sektion: Cart Project v1.0 | thepi | 2026-01-17

  Din lokale fil mangler eller har ændret denne sektion.

  LØSNING:
  1. Download server-filen først (deploy_download)
  2. Behold de låste sektioner i din lokale fil
  3. Tilføj din kode UDENFOR de låste sektioner
=================================================================
```

### Best Practice for Delte Filer

```php
<?php
// functions.php

// ═══════════════════════════════════════════════════════════════
// LOCKED: Project A | user1 | 2026-01-10
// ═══════════════════════════════════════════════════════════════
// [Project A kode - MÅ IKKE ÆNDRES]
// ═══════════════════════════════════════════════════════════════
// END LOCKED: Project A
// ═══════════════════════════════════════════════════════════════

// ═══════════════════════════════════════════════════════════════
// LOCKED: Project B | user2 | 2026-01-15
// ═══════════════════════════════════════════════════════════════
// [Project B kode - MÅ IKKE ÆNDRES]
// ═══════════════════════════════════════════════════════════════
// END LOCKED: Project B
// ═══════════════════════════════════════════════════════════════

// ═══════════════════════════════════════════════════════════════
// ACTIVE DEVELOPMENT - Ikke låst endnu
// ═══════════════════════════════════════════════════════════════
function work_in_progress() {
    // Denne kode kan ændres
}
```

---

## Best Practices

### DO ✓
- **Tjek status** før du starter arbejde
- **Lås filen** med beskrivende task-tekst
- **Brug realistisk TTL** (typisk 60-120 min)
- **Frigiv låsen** så snart du er færdig
- **Kommuniker** med teamet om større ændringer

### DON'T ✗
- Start ALDRIG arbejde på låst fil uden aftale
- Brug IKKE `--force` medmindre du er sikker
- Glem IKKE at frigive låsen
- Lås IKKE hele mapper unødvendigt

---

## Automatisk Blokering (Hook)

Systemet har en hook der automatisk:
1. Tjekker lock registry før `deploy_upload` og `deploy_sync`
2. **BLOKERER** hvis filen er låst af en anden bruger
3. **ADVARER** hvis filen har `caution` niveau

### Når du bliver blokeret:

```
=================================================================
  BLOCKED: File is LOCKED
=================================================================
  LOCKED by other-user: Working on cart feature (expires: 2026-01-17T12:30:00Z)

  To unlock, ask the other user or run:
    SSH: ~/path/.file-locks/unlock.sh '/path/to/file.php' --force
=================================================================
```

**Handlinger:**
1. Kontakt den anden bruger
2. Vent til låsen udløber
3. Eller brug force-unlock (FARLIGT)

---

## Registry Format

Lock data gemmes i: `~/path/.file-locks/registry.json`

```json
{
  "version": 1,
  "files": {
    "/var/www/.../file.php": {
      "user": "thepi",
      "session": "claude-abc123",
      "task": "Fixing cart bug",
      "level": "locked",
      "acquired": "2026-01-17T10:30:00Z",
      "expires": "2026-01-17T11:30:00Z",
      "ttl_minutes": 60
    }
  },
  "critical_paths": [
    "/var/www/site/wp-config.php",
    "/var/www/site/.htaccess"
  ]
}
```

---

## Fejlfinding

### "File locked by unknown"
- Nogen glemte at frigive låsen
- Tjek `expires` tidspunkt
- Brug `cleanup.sh` hvis udløbet
- Eller `--force` unlock

### "Could not acquire mutex"
- Flere samtidige lock-operationer
- Vent et øjeblik og prøv igen

### "jq not installed"
- Server mangler jq
- Kontakt administrator

---

## Kontakt

Ved problemer med lock-systemet:
1. Tjek `status.sh` for at se hvem der har låsen
2. Kontakt den pågældende bruger
3. Ved tekniske problemer: Check server logs
