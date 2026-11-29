# Import d'offres Tech & Sourcing ATS

JobPilot Africa propose trois connecteurs publics directs, sans clé API requise, pour alimenter le catalogue d'opportunités africaines et remote internationales :
1. **Greenhouse ATS** : `https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true`
2. **Lever ATS** : `https://api.lever.co/v0/postings/{site}?mode=json` (e.g. Wave, Paystack, Chipper Cash)
3. **Remotive Remote Jobs Feed** : `https://remotive.com/api/remote-jobs?category={category}&limit={limit}`

---

## 1. Connecteur Greenhouse ATS

Le connecteur lit l'API publique Job Board de Greenhouse, sans clé et sans
soumettre de candidature. Documentation : https://docs.greenhouse.io/job-board.html

Il faut fournir le véritable identifiant du portail employeur (`board_token`),
pas déduire cet identifiant du nom de l'entreprise. Les portails peuvent changer
de fournisseur ou disparaître. Un statut 404 n'est pas un catalogue vide valide.

### Aperçu puis import

```bash
python -m jobpilot.services.source_service --board BOARD_TOKEN --company "Entreprise"
python -m jobpilot.services.source_service --board BOARD_TOKEN --company "Entreprise" --save
```

L'outil MCP `import_greenhouse_jobs(board, company, save=False)` et
`POST /api/sources/greenhouse/import` offrent le même parcours. Exemple JSON :

```json
{"board": "BOARD_TOKEN", "company": "Entreprise", "save": false}
```

---

## 2. Connecteur Lever ATS

Le connecteur interroge l'endpoint public JSON de Lever :
`https://api.lever.co/v0/postings/{site}?mode=json`

### Utilisation

```python
# Via FastMCP
import_lever_jobs(site="paystack", company="Paystack", save=True)
```

Ou via l'API REST Starlette :
`POST /api/sources/lever/import`
```json
{
  "site": "wave",
  "company": "Wave Mobile Money",
  "save": true
}
```

* Filtre automatiquement les postes localisés dans les 55 pays de l'Union Africaine ou explicitement éligibles au télétravail (`Remote / Panafricain`).
* Extrait les compétences techniques depuis les descriptions.
* Enregistre la traçabilité complète dans `job_sources` (`provider = 'lever'`).

---

## 3. Connecteur Remotive Remote Feed

Le connecteur interroge l'API ouverte de Remotive :
`https://remotive.com/api/remote-jobs?category={category}&limit={limit}`

### Utilisation

```python
# Via FastMCP
import_remote_jobs(category="software-dev", limit=30, save=True)
```

Ou via l'API REST Starlette :
`POST /api/sources/remote/import`
```json
{
  "category": "software-dev",
  "limit": 30,
  "save": true
}
```

* Filtre automatiquement les postes "Worldwide", "Global", "Anywhere" ou ciblant expressément un pays de l'Union Africaine.
* Catégories disponibles : `software-dev`, `data`, `devops`, `product`, `qa`.
* Enregistre la provenance (`provider = 'remotive'`).

---

## 4. Moteur de Recherche et Scraping 100% Autonome

JobPilot Africa dispose d'un **planificateur d'arrière-plan autonome** (`AutonomousScheduler`) intégré au cycle de vie du serveur web (`lifespan`). Il fonctionne en totale indépendance sans aucune intervention humaine :

### Fonctionnement du cycle autonome
1. **Scraping multi-sources** : Ingestion automatique des portails Greenhouse configurés ou par défaut, des sites Lever ATS (Wave, Paystack...) et du flux mondial Remotive.
2. **Matching & Évaluation** : Détection immédiate des correspondances avec les candidats actifs ayant activé leurs alertes.
3. **Notification en direct** : Envoi instantané d'une alerte personnalisée par WhatsApp ou Telegram si le candidat a connecté son compte.
4. **Traçabilité & Métriques** : Sauvegarde de chaque exécution dans la table `autonomous_scheduler_runs`.

### Variables d'environnement
* `AUTO_SCRAPE_ENABLED` : `1` (activé par défaut, `0` pour désactiver).
* `AUTO_SCRAPE_INTERVAL_HOURS` : Intervalle en heures entre deux cycles (défaut : `6`, min : `1`, max : `168`).

### Déclenchement & Inspection
* **API REST** :
  - `GET /api/scheduler/status` : État, intervalle, dernier et prochain cycle.
  - `POST /api/scheduler/run` : Déclenche un cycle immédiat.
  - `POST /api/scheduler/config` : Met à jour la cadence ou l'état actif/pause.
* **Outils FastMCP** :
  - `trigger_autonomous_discovery_cycle` : Déclenche le cycle complet à la demande d'un agent IA.
  - `get_autonomous_scheduler_status` : Consultez l'état du scheduler.
* **Interface Web** :
  - Bandeau interactif dans l'onglet Offres Tech avec indicateur pulsant, suivi du prochain passage et bouton de lancement instantané.

`save` doit être un booléen. Par défaut aucune offre n'est enregistrée. L'import
peut être relancé : l'identité fournisseur + portail + identifiant externe évite
les doublons. La mise à jour de la collecte est transactionnelle et conserve la
date de première observation. Un échec de validation n'importe aucune annonce.

Les champs `source`, `source_url`, `source_location` et `last_seen_at` sont exposés
par la recherche et le détail des offres, dans l'API et les modèles MCP. Les dates
sont celles d'une observation de l'API, pas des garanties de disponibilité future.

## Périmètre actuel

- Sélection par nom de pays africain explicite dans la localisation de l'annonce.
- Aucun pays n'est déduit du texte général de l'entreprise ou de sa description.
- Les localisations par ville seule, « EMEA », « Africa » ou « Remote » sans pays
  sont ignorées. Ce choix privilégie la précision au volume.
- Une localisation multipays est conservée intégralement dans `source_location` ;
  le champ `country` utilise un pays détecté et ne représente pas toute la liste.
- Tous les métiers et niveaux peuvent être présents dans la source ; il n'existe
  pas encore de classification fiable par métier ou niveau de séniorité.
- Les compétences extraites sont des mentions, stockées comme non obligatoires.
- L'indication remote provient uniquement du champ de localisation et n'établit
  aucune éligibilité automatique par pays.
- Les offres absentes d'une collecte suivante ne sont ni supprimées ni déclarées
  fermées. Une vérification de fermeture dédiée reste à développer.
- Le nom d'entreprise est fourni par l'opérateur, pas certifié par le connecteur.

Le réseau est limité à l'hôte API Greenhouse, avec un identifiant de portail
contraint, sans redirections, délai de 15 secondes et réponse limitée à 5 Mo.
Le connecteur est disponible par CLI/API/MCP et depuis le panneau
« Importer des offres · Greenhouse » de l'onglet Offres Tech.

## Depuis le tableau de bord

1. Ouvrir le panneau d'import dans Offres Tech.
2. Renseigner l'identifiant exact du portail Greenhouse et le nom d'entreprise.
3. Cliquer sur « Prévisualiser les offres ». Aucun enregistrement n'est effectué.
   L'aperçu affiche les annonces reçues, retenues et ignorées pour leur localisation,
   ainsi que les liens employeur et les compétences mentionnées.
4. Cliquer sur « Importer dans le catalogue » pour enregistrer les annonces retenues.
   L'import relit le portail : le contenu final peut différer de l'aperçu.
5. Le catalogue est actualisé sur place. Les cartes importées affichent leur source
   Greenhouse et leur date de dernière collecte.

Une modification du portail ou de l'entreprise efface l'aperçu précédent.
Un portail sans annonce retenue ne propose pas d'import. Si l'enregistrement
réussit mais l'actualisation du catalogue échoue, un bouton permet de relancer
uniquement cette actualisation. Une erreur réseau pendant l'import ne permet pas
de confirmer l'enregistrement : vérifier le catalogue avant de réessayer.

L'interface est disponible en français et en anglais.

## Actualisation automatique configurée

Plusieurs portails peuvent être configurés avec une variable d'environnement :

```text
GREENHOUSE_SOURCES=[{"board":"BOARD_TOKEN","company":"Entreprise"},{"board":"AUTRE_BOARD","company":"Autre entreprise"}]
```

Déclencher une collecte manuelle ou planifiée :

```text
POST /api/sources/refresh
GET /api/sources/runs?limit=20
```

Le refresh MCP s'appelle `refresh_configured_job_sources`. Chaque source est
traitée indépendamment. Une erreur réseau ou invalide est enregistrée dans
`source_refresh_runs` sans interrompre les autres portails.

Cette fonctionnalité fournit l'actualisation déclenchée et son journal.
La planification périodique doit être exécutée par un scheduler externe (cron,
service Windows ou orchestrateur), qui appelle régulièrement `/api/sources/refresh`.

## Planifier sur Windows

Un refresh quotidien peut être enregistré dans le Planificateur de tâches
Windows avec le script inclus :

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup_job_refresh_task.ps1 `
  -GreenhouseSourcesJson '[{"board":"BOARD_TOKEN","company":"Entreprise"}]' `
  -StartTime "02:00"
```

L'action quotidienne lance :

```text
python -m jobpilot.services.source_service --refresh-configured
```

Le même script peut être lancé immédiatement :

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\refresh_job_sources.ps1 `
  -GreenhouseSourcesJson '[{"board":"BOARD_TOKEN","company":"Entreprise"}]'
```
