# PHEA → QIA

Petite application Windows pour remplacer automatiquement `PHEA` par `QIA` dans le fichier texte d’un module.

## Utilisation

1. Lancez `PHEA_QIA_Converter.exe`.
2. Ouvrez **Paramètres du dossier** et sélectionnez le dossier qui contient les fichiers texte. Le chemin est mémorisé pour les prochaines utilisations.
3. Scannez le QR code du module dans le champ **Nom du module**. Les formats acceptés sont `P204-18` et `P204-16`.
4. Cliquez sur **Remplacer PHEA par QIA** ou validez avec Entrée.

Pour le module `P204-18`, l’application modifie `P204-18.txt` dans le dossier choisi. Toutes les occurrences exactes de `PHEA` dans le contenu sont remplacées. Si aucune occurrence n’est trouvée, le fichier reste inchangé et l’application l’indique.

Avant chaque modification, une copie de sauvegarde est créée à côté du fichier, par exemple `P204-18.txt.bak`. Si ce nom existe déjà, un numéro est ajouté.

Le chemin du dossier est enregistré dans `%APPDATA%\PHEA_QIA_Converter\settings.json`.

## Créer l’exécutable sur Windows

Sur un PC Windows avec Python 3.12 et GitHub Desktop ou un navigateur :

1. Créez un dépôt GitHub vide, par exemple `PHEA_QIA_Converter`.
2. Téléversez dans le dépôt tous les fichiers de cette archive, y compris le dossier caché `.github`.
3. Enregistrez-les sur la branche `main`. Cette action lance la compilation Windows.
4. Dans **Actions**, ouvrez la dernière exécution terminée du workflow **Construire l'executable Windows**.
5. Téléchargez l’artefact `PHEA_QIA_Converter-Windows` et décompressez-le pour récupérer `PHEA_QIA_Converter.exe`.

L’artefact reste disponible pendant 30 jours. Le workflow peut aussi être lancé manuellement depuis **Actions** avec **Run workflow**.

Pour compiler directement sur un PC Windows, lancez `build_windows.bat`. Pour lancer le programme depuis le code source, utilisez `run_windows.bat`.

## Fichiers du projet

- `app.py` : interface et traitement du fichier texte.
- `.github/workflows/build-windows.yml` : compilation automatique de l’exécutable par GitHub Actions.
- `build_windows.bat` : compilation locale sur Windows.
- `run_windows.bat` : lancement depuis le code source.
