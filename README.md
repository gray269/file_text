# PHEA → QIA

Petite application Windows pour remplacer `PHEA` par `QIA` dans le fichier texte d’un module. L’interface reprend le bandeau, les couleurs et le logo EXOSENS fournis.

## Utilisation

1. Lancez `PHEA_QIA_Converter.exe`.
2. Dans le bandeau **Fichier**, choisissez **Choisir le dossier source…**. Le bouton **CHOISIR…** permet aussi de le faire depuis l’écran d’accueil. Le chemin est mémorisé pour les prochaines utilisations.
3. Scannez le QR code du module dans le champ **Numéro**. Les formats acceptés sont `P204-18` et `P204-16`.
4. Cliquez sur **VALIDER** ou validez le scan avec Entrée.

Pour le module `P204-18`, l’application modifie `P204-18.txt` dans le dossier sélectionné. Toutes les occurrences exactes de `PHEA` dans le contenu sont remplacées. Si aucune occurrence n’est trouvée, le fichier reste inchangé et l’application l’indique. Aucun fichier `.bak` n’est créé.

Le chemin du dossier est enregistré dans `%APPDATA%\PHEA_QIA_Converter\settings.json`.

## Créer l’exécutable sur Windows

Sur un PC Windows avec Python 3.12 et GitHub Desktop ou un navigateur :

1. Créez un dépôt GitHub vide, par exemple `PHEA_QIA_Converter`.
2. Téléversez dans le dépôt tous les fichiers de cette archive, y compris les dossiers cachés `.github` et `assets`.
3. Enregistrez-les sur la branche `main`. Cette action lance la compilation Windows.
4. Dans **Actions**, ouvrez la dernière exécution terminée du workflow **Construire l'executable Windows**.
5. Téléchargez l’artefact `PHEA_QIA_Converter-Windows` et décompressez-le pour récupérer `PHEA_QIA_Converter.exe`.

L’artefact reste disponible pendant 30 jours. Le workflow peut aussi être lancé manuellement depuis **Actions** avec **Run workflow**.

Pour compiler directement sur un PC Windows, lancez `build_windows.bat`. Pour lancer le programme depuis le code source, utilisez `run_windows.bat`.

## Fichiers du projet

- `app.py` : interface, menu Fichier et remplacement dans le fichier texte.
- `assets/` : logo EXOSENS et icône fournis.
- `.github/workflows/build-windows.yml` : compilation automatique de l’exécutable par GitHub Actions.
- `build_windows.bat` : compilation locale sur Windows.
- `run_windows.bat` : lancement depuis le code source.
