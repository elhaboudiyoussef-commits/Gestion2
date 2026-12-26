# Gestion Commerciale (v2)

Application de bureau Windows : Python, customtkinter, sqlite3, reportlab, matplotlib, keyring.

## Installation et lancement
```bash
pip install -r requirements.txt
python main.py
```

## Structure
```
ui/ (Claude B)  ->  services/  ->  repositories/  ->  database/ (db.py, schema.sql)
config/ utils/ tests/ main.py dump.py
```

## Données
`%APPDATA%/GestionCommerciale/` : `gestion.db`, `logs/app.log`, `backups/`.

## Sauvegarde / restauration
- Automatique : `backups/auto_AAAAMMJJ.db` (au démarrage, puis écrasée à la fermeture), 7 jours conservés.
- Manuelle : Paramètres → Sauvegarder / Restaurer (administrateur). Une copie `avant_restauration_*.db` est créée avant chaque restauration.

## Tests
```bash
python -m unittest discover -s tests -t . -v
```

## Générer l'exécutable (PyInstaller)
```bash
pip install pyinstaller
pyinstaller --noconsole --name GestionCommerciale --icon assets/icon.ico --add-data "database/schema.sql;database" --hidden-import keyring.backends.Windows main.py
```

## Passer le code à Claude
```bash
python dump.py    # génère ALL_CODE.txt
```
