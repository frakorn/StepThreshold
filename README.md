# StepThreshold — My Steps

Contapassi Android minimale, costruito con **Capacitor 8** e un plugin nativo Java che legge direttamente il sensore hardware `TYPE_STEP_COUNTER` del telefono.

Nessun account, nessun cloud, nessuna pubblicità: i dati restano sul dispositivo.

## Funzionalità

- **Conteggio passi dal sensore hardware**: usa il contapassi integrato nel telefono (basso consumo, conta anche ad app chiusa).
- **Avvia / Pausa / Riprendi**: il conteggio si può sospendere e riprendere senza perdere i passi accumulati.
- **Reset personalizzabile**: bottom-sheet con "Reset a 0" oppure impostazione di un valore iniziale a scelta.
- **Reset automatico a mezzanotte** (ora locale), con controlli multipli (timer, check periodico, ritorno in primo piano) perché i timer possono essere sospesi in background.
- **Gestione riavvio del telefono**: il sensore riparte da zero dopo un reboot, l'app ricalcola la baseline senza produrre valori negativi.
- **Pannello diagnostico**: stato del permesso, presenza del sensore, listener attivo, ultimo valore letto e tempo dall'ultimo evento.
- **Persistenza locale** tramite `localStorage`.

## Come funziona

Il sensore `TYPE_STEP_COUNTER` restituisce il **totale dei passi dall'ultimo avvio del telefono**. L'app non conta i singoli eventi, ma calcola i delta:

```
passi = accumulato + (totale_sensore_attuale - baseline)
```

- `baseline` è il totale del sensore al momento in cui è partito il segmento di conteggio corrente.
- `accumulato` contiene i passi dei segmenti già chiusi (pause).

Così i passi fatti con l'app chiusa vengono comunque conteggiati alla riapertura, finché il telefono non viene riavviato.

## Struttura del progetto

```
.
├── www/
│   ├── index.html          # UI + logica JS (single page)
│   └── capacitor.js        # runtime Capacitor per il bridge JS ↔ nativo
├── android/
│   └── app/src/main/
│       ├── AndroidManifest.xml                         # permesso ACTIVITY_RECOGNITION
│       └── java/com/personale/mysteps/
│           ├── MainActivity.java                       # registra il plugin
│           └── StepCounterPlugin.java                  # plugin nativo sul sensore
├── resources/
│   └── make-icon.py        # generatore icona launcher (Pillow)
├── capacitor.config.json
└── package.json
```

### API del plugin `StepCounter`

| Metodo / evento | Descrizione |
|---|---|
| `start()` | Richiede il permesso `ACTIVITY_RECOGNITION` e registra il listener sul sensore |
| `getTotal()` | Restituisce l'ultimo totale letto dal sensore (`{ value }`) |
| `status()` | Diagnostica: permesso, sensore presente, listener registrato, ultimo valore |
| evento `steps` | Emesso a ogni aggiornamento del sensore (`{ value }`) |

## Requisiti

- Node.js 18+
- JDK 21 (es. Eclipse Temurin)
- Android SDK con platform 36 e build-tools (minSdk 24, targetSdk 36)
- Un telefono Android con sensore contapassi

## Build

```bash
npm install
npx cap sync android
cd android
./gradlew assembleDebug        # Windows: gradlew.bat assembleDebug
```

L'APK viene generato in `android/app/build/outputs/apk/debug/app-debug.apk`.

> Se Gradle non trova l'SDK, crea `android/local.properties` con:
> ```
> sdk.dir=C:\\Users\\<utente>\\AppData\\Local\\Android\\Sdk
> ```

### Installazione sul telefono

```bash
adb install -r android/app/build/outputs/apk/debug/app-debug.apk
```

Oppure copia l'APK sul telefono e installalo abilitando "Installa da origini sconosciute". Al primo avvio concedi il permesso **Attività fisica**.

## Icona

L'icona del launcher (sneaker bianca su gradiente viola → teal) si rigenera con:

```bash
pip install pillow
python resources/make-icon.py apply A android/app/src/main/res
```

## Limitazioni note

- Il conteggio con app chiusa dipende dal sensore hardware: dopo un **riavvio del telefono** i passi fatti prima del reboot e non ancora letti dall'app vanno persi.
- Il reset di mezzanotte avviene alla prima occasione utile in cui l'app è attiva o torna in primo piano.
- Alcuni produttori (risparmio energetico aggressivo) possono ritardare gli eventi del sensore.

## Stack

- [Capacitor](https://capacitorjs.com/) 8
- Java (plugin nativo Android)
- HTML / CSS / JavaScript vanilla
