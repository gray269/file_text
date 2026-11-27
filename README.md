# PHEA → QIA

Application Windows de remplacement de texte dans les fichiers `.txt` des plateaux. Elle intègre le symbole EXOSENS fourni ; la capture de la barre d’outils sert uniquement de référence visuelle et n’est pas intégrée.

## Onglet Utilisation

La page d’accueil contient uniquement le champ **Numéro** et le bouton **VALIDER**. Scannez le QR code du plateau (par exemple `P204-18` ou `P204-16`), puis validez avec le bouton ou la touche Entrée.

L’application trouve le fichier correspondant dans le dossier source, par exemple `P204-18.txt`, et remplace toutes les occurrences du texte configuré. Si aucune occurrence n’est trouvée, le fichier reste inchangé. Aucun fichier `.bak` n’est créé.

## Onglet Paramètres

L’onglet **Paramètres** demande une connexion avant d’afficher ses réglages :

- Utilisateur : `ADMIN`
- Mot de passe : `EOL`

Après connexion, le dossier source et les deux textes de remplacement peuvent être modifiés. Cliquez sur **ENREGISTRER LES PARAMÈTRES** pour les conserver. **DÉCONNEXION** reverrouille l’onglet.

Les paramètres sont enregistrés dans `%APPDATA%\PHEA_QIA_Converter\settings.json`.

## Créer l’exécutable sur Windows

Sur un PC Windows avec Python 3.12 et GitHub Desktop ou un navigateur :

1. Créez un dépôt GitHub vide, par exemple `PHEA_QIA_Converter`.
2. Téléversez dans le dépôt tous les fichiers de cette archive, y compris `.github` et `assets`.
3. Enregistrez-les sur la branche `main`. Cette action lance la compilation Windows.
4. Dans **Actions**, ouvrez la dernière exécution terminée du workflow **Construire l'executable Windows**.
5. Téléchargez l’artefact `PHEA_QIA_Converter-Windows` et décompressez-le pour récupérer `PHEA_QIA_Converter.exe`.

L’artefact reste disponible pendant 30 jours. Le workflow peut aussi être lancé manuellement depuis **Actions** avec **Run workflow**.

Pour compiler directement sur un PC Windows, lancez `build_windows.bat`. Pour lancer le programme depuis le code source, utilisez `run_windows.bat`.
