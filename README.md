# Tableau de score de tennis de table

Un tableau de score mural fait maison : une matrice LED 16×16 (4 panneaux WS2812B 8×8) pilotée par un ESP32, deux boutons arcade, et bientôt deux télécommandes ESP32 en Bluetooth (BLE), aimantées sous la table de chaque côté.

![Vue éclatée du boîtier](boitier/img/eclate.png)

## Boîtier mural (`boitier/`)

155 × 201 × 45 mm, 4 pièces imprimables sans supports (testé pour une Bambu P2S) :

| Fichier | Matière | Sens sur le plateau |
|---|---|---|
| `stl/1_coque_face_avant.stl` | PLA/PETG foncé | face avant contre le plateau |
| `stl/2_grille.stl` | PLA noir mat | encoches vers le haut |
| `stl/3_diffuseur_PLA_blanc.stl` | PLA blanc, 3 couches de 0,2 mm | à plat |
| `stl/4_dos.stl` | PLA/PETG | face mur contre le plateau |

La grille sépare la lumière de chaque LED (pixels carrés nets), le diffuseur adoucit. Quatre piliers du dos plaquent les panneaux, l'ESP32 DevKit se clipse au dos, le câble USB entre par une encoche en bas. Fixation murale par deux trous de serrure espacés de 100 mm.

**Matériel** : 4 vis M3×10 tête fraisée, 2 vis murales Ø4 (tête ≤ 8 mm), mousse adhésive 2 mm pour le bout des piliers, un collier de serrage.

**Montage**
1. Vérifie qu'un panneau et un bouton rentrent dans la coque imprimée.
2. Monte les boutons par l'avant, serre les écrous.
3. Coque face contre la table : diffuseur, grille (encoches vers les LEDs), puis les 4 panneaux, LEDs vers la grille.
4. Colle une pastille de mousse au bout de chaque pilier du dos.
5. Clipse l'ESP32 (broches vers le dos) : côté antenne dans les rainures, puis appuie côté USB.
6. Câble : data → DIN du 1er panneau, 5 V/GND vers les 4 panneaux, chaque bouton entre un GPIO et GND.
7. Passe le câble USB par l'encoche du bas, serre-le avec le collier.
8. Ferme avec les 4 vis M3.

> **Alimentation** : 256 LEDs en blanc à fond peuvent tirer ~15 A. Limite la consommation dans le code (`FastLED.setMaxPowerInVoltsAndMilliamps(5, 2000)`) ou utilise une alimentation 5 V dédiée.

### Modifier le modèle

Toutes les cotes sont en haut de `boitier/boitier_matrice.py` (pas des LEDs, diamètre des boutons, taille de l'ESP32, épaisseurs…).

```sh
pip install manifold3d trimesh numpy
cd boitier && python3 exporter.py ../docs   # régénère stl/ et les maillages de docs/
```

Cotes standard à vérifier sur ton matériel : panneaux de 65 mm (`PAS_LED` = 8,125), boutons de 30 mm (`BTN_TROU`), ESP32 DevKit 38 broches 55 × 28 mm (`ESP_L`, `ESP_W`).

### Vue 3D et notice

`docs/` contient une page avec la vue 3D manipulable (vue éclatée), la notice et les téléchargements. Pour la publier : *Settings → Pages → Deploy from a branch → `main` / `docs`*.

## À venir

- Télécommandes BLE (ESP32) et leur boîtier aimanté
- Code du tableau de score
