# TC001-SST

Sous-titres français en direct sur une matrice **Ulanzi TC001**. L’application Windows écoute le micro, transcrit localement avec Vosk et envoie les mots stabilisés au TC001 par USB. Elle affiche aussi la phrase en cours et conserve les phrases terminées dans l’historique.

## Installation

1. Ouvrir la [page d’installation](https://ohm.libre.ovh/TC001-SST/) dans Chrome ou Edge sur ordinateur. Brancher le TC001 avec un câble USB de données et cliquer sur **Installer le firmware USB**. L’installation remplace le firmware présent.
2. Télécharger et lancer [TC001-SST-Setup-x64.exe](https://github.com/Open-Hardware-Montpellier/TC001-SST/releases/latest/download/TC001-SST-Setup-x64.exe). L’installeur contient Python, Vosk et le modèle français Rapide. Il ajoute TC001-SST au menu Démarrer. L’installeur de cette version est non signé.
3. Dans TC001-SST, choisir le micro et le port COM, puis cliquer sur **Démarrer**. Décocher **Envoyer vers** pour utiliser les sous-titres uniquement sur le PC.

Si le port est absent, tester un câble de données et regarder dans le Gestionnaire de périphériques Windows si l’adaptateur USB-série CH340 apparaît. Si une entrée audio MME renvoie une erreur, essayer l’entrée WASAPI du même micro.

## Défilement

Le curseur **Vitesse max. de la matrice** agit pendant l’écoute et démarre à 48 pixels par seconde. Si le texte arrive plus vite que l’écran ne peut l’afficher, la matrice privilégie les mots récents. L’historique Windows conserve les phrases transcrites.

## Mode Précis

Télécharger et extraire le [modèle français complet de Vosk](https://alphacephei.com/vosk/models/vosk-model-fr-0.22.zip). Placer le dossier `vosk-model-fr-0.22` à côté de `TC001-SST.exe` (par défaut sous `%LOCALAPPDATA%\Programs\TC001-SST`), puis rouvrir l’application. Le mode **Précis** apparaît automatiquement. Le modèle complet se charge plus lentement.

## Développement

Utiliser Python 64 bits sous Windows et le [modèle français léger](https://alphacephei.com/vosk/models/vosk-model-small-fr-0.22.zip), extrait dans la racine du dépôt. Les commandes suivantes démarrent l’interface depuis les sources.

```powershell
py -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& '.\Ouvrir sous-titres.cmd'
```

Le firmware se compile pour `esp32:esp32:esp32` avec Arduino-ESP32 2.0.17, Adafruit GFX 1.12.6 et Adafruit NeoPixel 1.12.4. Le manifeste Web Serial indique les quatre fichiers et leurs adresses de flash.

```powershell
arduino-cli compile --fqbn esp32:esp32:esp32 --output-dir build tc001_matrix
arduino-cli upload --fqbn esp32:esp32:esp32 --port COM10 --input-dir build tc001_matrix
```

Adapter le port avant l’upload. Pour reconstruire l’installeur, installer [Inno Setup 6](https://jrsoftware.org/isinfo.php), puis exécuter `packaging/build.ps1`. Le résultat se trouve dans `release`.

## Composants

- [Vosk et modèles français](https://alphacephei.com/vosk/models), [sounddevice](https://github.com/spatialaudio/python-sounddevice) et [pySerial](https://github.com/pyserial/pyserial) côté PC.
- [Arduino-ESP32 2.0.17](https://github.com/espressif/arduino-esp32/tree/2.0.17), [Adafruit GFX](https://github.com/adafruit/Adafruit-GFX-Library/tree/1.12.6) et [Adafruit NeoPixel](https://github.com/adafruit/Adafruit_NeoPixel/tree/1.12.4) côté firmware. [Documentation matérielle du TC001](https://github.com/rroels/ulanzi_tc001_hardware).
- [ESP Web Tools](https://esphome.github.io/esp-web-tools/) pour l’installation USB depuis GitHub Pages.

## Utilisation de ChatGPT

J’ai utilisé ChatGPT (GPT-6.2 Sol) pour réaliser ce projet.
