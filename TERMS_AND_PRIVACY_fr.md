# Conditions d'Utilisation et Confidentialité — SupraPDF Studio

**SupraPDF Studio v1.1.0 Onyx (2026) - Copyright (c) 2026 Juan David Cortés Vaca**  
**Licence :** GNU Affero General Public License v3.0 (`GNU AGPL-3.0-only`)

---

## 1. Application 100 % Hors-Ligne (Zéro Télémétrie d'Utilisation)
- **Zéro Appel Cloud :** L'application de bureau `SupraPDF Studio` (`SupraPDF_Studio.exe`) fonctionne **100 % hors-ligne**. Toutes les opérations sont exécutées localement en mémoire vive ; aucun document ni aucune métadonnée ne quitte jamais votre ordinateur.
- **Zéro Télémétrie en Cours d'Exécution :** L'application n'envoie jamais vos documents, statistiques d'utilisation ni identifiants matériels.
- **Moteurs Natifs Locaux :** `PyMuPDF`, `pikepdf` (`qpdf`) et l'OCR natif de Windows (`Windows.Media.Ocr`) traitent vos fichiers localement.

## 2. Transparence de l'Installateur Windows
- Contrairement à l'application (100 % hors-ligne), **l'installateur Windows envoie un unique événement anonyme d'installation (`installer_completed`) via Google Analytics 4 Measurement Protocol, uniquement pour comptabiliser les installations**.
- La requête contient uniquement un UUID aléatoire éphémère, la version (`1.1.0`), le nom de code (`Onyx`) et la plateforme (`Windows`), sans aucune donnée personnelle ni identifiant persistant. Elle est non bloquante et échoue silencieusement sans connexion Internet.

## 3. Souveraineté Documentaire et Licence Libre
- Vous conservez l'entière propriété et confidentialité de tous vos fichiers traités.
- SupraPDF Studio est distribué sous licence **GNU AGPL-3.0-only** (voir `LICENSE` et `THIRD_PARTY_NOTICES.md`).

## 4. Dépôt et Contact
- Dépôt Officiel des Versions : https://github.com/juacortesva/suprapdf-studio-releases
- Site Officiel : https://suprapdf.studio
- Contact : juacortesva@unal.edu.co
