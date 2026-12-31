#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
br_lineups_gui.py — interface GTK4 / libadwaita pour br_lineups.py

Place ce fichier à côté de br_lineups.py puis :
    python3 br_lineups_gui.py

Dépendances système (pas de pip) :
    Fedora : sudo dnf install python3-gobject gtk4 libadwaita
    Debian : sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
    Arch   : sudo pacman -S python-gobject gtk4 libadwaita
    (les drapeaux sont des emojis : il faut une police emoji, ex. Noto Color Emoji)

Fonctions :
    * choix du mode au démarrage : RB terrestre mixte, RB naval mixte, infanterie (« pas encore »)
    * barre latérale des nations (drapeaux), filtres par BR, recherche par nom
    * cartes : vignette, nom, classe, BR, drapeau d'origine et étiquette Premium / Event / Pack
    * colonne CAS / hélicoptères à côté de chaque lineup
    * langues : français, anglais, allemand, italien, espagnol, russe ; réglages sauvegardés (slots par mode)
    * export PDF (réutilise render_pdf, en anglais) et actualisation du cache de l'API

Drapeaux et sous-arbres (ex. véhicules grecs dans l'arbre israélien) :
    le drapeau d'un véhicule est déduit, dans l'ordre :
      1. de ~/.config/wt_lineups/flags.json (tes corrections, voir plus bas) ;
      2. du pays écrit dans l'identifiant (a_7e_greece, f_16a_belgium, mig_23mf_hungary…) ;
      3. sinon du drapeau de l'arbre.
    (Les préfixes courts comme br_ ou be_ sont volontairement ignorés : be_6, br_20 et ro_43
    sont des avions, pas des véhicules brésiliens, belges ou roumains.)
    Pour vérifier ce que l'API donne vraiment :  python3 br_lineups_gui.py --prefixes
    Pour corriger un cas, flags.json accepte un identifiant exact ou un préfixe finissant par "_" :
        {"il_some_greek_tank": "GR", "gr_": "GR"}

Vignettes : champ "images" de l'API (clés tentées : image, techtree, icon, thumbnail).
Si rien n'apparaît : `python3 br_lineups.py --inspect leopard`, puis ajuste IMAGE_KEYS.
"""

import argparse
import json
import sys
import threading
import unicodedata
import time
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import br_lineups as br  # noqa: E402

IMAGE_KEYS = ("image", "techtree", "icon", "thumbnail")
IMG_DIR = br.CACHE_DIR / "img"
IMG_DELAY = 0.25                    # reste sous la limite de 120 req/min par thread
ROW_W = 270                         # largeur d'une ligne véhicule (image à gauche, texte à droite)
THUMB_W, THUMB_H = 80, 50           # taille FIXE des vignettes (indépendante de l'image source)

BANDS = [("all", None), ("1.0–3.0", (1.0, 3.0)), ("3.3–5.0", (3.3, 5.0)),
         ("5.3–7.0", (5.3, 7.0)), ("7.3–9.0", (7.3, 9.0)), ("9.3+", (9.3, 99.0))]

# --------------------------------------------------------------------------- #
#  Langues                                                                     #
# --------------------------------------------------------------------------- #
LANG_NAMES = {"fr": "Français", "en": "English", "de": "Deutsch", "it": "Italiano",
              "es": "Español", "ru": "Русский"}
STRINGS = {
    "fr": {
        "br_changes": "Changements de BR", "br_detected": "Détectés le {d}", "see_all": "Voir tout ({n})", "see_less": "Réduire", "copy": "Copier le lineup", "t_copied": "Lineup copié", "more_results": "{n} autres lineups : précise la recherche",
        "all": "Tout", "nations": "Nations", "search": "Rechercher", "refresh": "Actualiser depuis l'API",
        "export": "Exporter en PDF", "prefs": "Préférences", "search_ph": "Nom de véhicule",
        "loading": "Chargement des véhicules…", "load_fail": "Échec du chargement",
        "empty": "Aucun lineup", "empty_desc": "Change de filtre ou de nation.",
        "n_lineups": "{n} lineups", "n_vehicles": "{n} véhicules",
        "air_cas": "Avions CAS", "air_heli": "Hélicoptères",
        "tag_premium": "Premium", "tag_event": "Event", "tag_pack": "Pack", "tag_market": "Marketplace",
        "p_page": "Lineups", "p_comp": "Composition", "p_gap": "Écart de BR",
        "p_gap_sub": "0.4 = un palier, 1.0 = fenêtre de matchmaking",
        "p_slots": "Slots",
        "p_incl": "Inclure", "p_prem": "Premium, packs et événements",
        "p_cas": "Inclure les avions jusqu’à +1,0 BR", "p_cas_warning": "Attention : un avion au-dessus du BR terrestre augmente le BR maximal de la lineup et peut donc vous faire affronter des adversaires d’un BR supérieur.", "p_heli": "Hélicoptères",
        "p_ui": "Interface", "p_lang": "Langue",
        "t_refreshed": "Données actualisées", "t_slot": "Slot inconnu : {s}",
        "t_pdf_ok": "PDF enregistré : {n}", "t_pdf_ko": "Échec de l'export : {e}",
        "p_about": "À propos", "p_version": "Version", "p_check_update": "Rechercher une mise à jour", "t_up_to_date": "Vous avez la dernière version ({v})", "t_update_avail": "Nouvelle version disponible : {v}", "t_update_ko": "Vérification impossible : {e}", "p_download": "Télécharger",
        "p_air": "Avions (chasseurs, attaquants, bombardiers)", "air_naval": "Avions",
        "mode_title": "Choisis un mode", "mode_ground": "RB terrestre mixte",
        "mode_ground_desc": "Chars, véhicules légers, DCA, avec CAS et hélicoptères en option",
        "mode_ground_note": "L’ajout d’avions jusqu’à +1,0 BR est facultatif et se règle dans les Préférences. Le BR le plus élevé de toute la lineup, avions compris, détermine le matchmaking : des chars à 13,3 avec un avion à 14,3 seront donc considérés comme une lineup à 14,3.",
        "mode_naval": "RB naval mixte", "mode_naval_desc": "Bateaux, destroyers, croiseurs et cuirassés",
        "mode_inf": "Infanterie", "mode_inf_desc": "Pas encore disponible dans le jeu", "not_yet": "Pas encore",
        "not_yet_toast": "Le mode infanterie n'existe pas encore dans le jeu.",
        "change_mode": "Changer de mode", "p_ask_mode": "Demander le mode au démarrage",
    },
    "en": {
        "br_changes": "BR changes", "br_detected": "Detected on {d}", "see_all": "Show all ({n})", "see_less": "Show less", "copy": "Copy lineup", "t_copied": "Lineup copied", "more_results": "{n} more lineups: refine your search",
        "all": "All", "nations": "Nations", "search": "Search", "refresh": "Refresh from the API",
        "export": "Export to PDF", "prefs": "Preferences", "search_ph": "Vehicle name",
        "loading": "Loading vehicles…", "load_fail": "Couldn't load vehicles",
        "empty": "No lineups", "empty_desc": "Try another filter or nation.",
        "n_lineups": "{n} lineups", "n_vehicles": "{n} vehicles",
        "air_cas": "CAS aircraft", "air_heli": "Helicopters",
        "tag_premium": "Premium", "tag_event": "Event", "tag_pack": "Pack", "tag_market": "Marketplace",
        "p_page": "Lineups", "p_comp": "Composition", "p_gap": "BR gap",
        "p_gap_sub": "0.4 = one BR step, 1.0 = matchmaking window",
        "p_slots": "Slots",
        "p_incl": "Include", "p_prem": "Premium, pack and event vehicles",
        "p_cas": "Include aircraft up to +1.0 BR", "p_cas_warning": "Warning: an aircraft above your ground BR raises the lineup’s maximum BR and may put you in battles against higher-BR opponents.", "p_heli": "Helicopters",
        "p_ui": "Interface", "p_lang": "Language",
        "t_refreshed": "Data refreshed", "t_slot": "Unknown slot: {s}",
        "t_pdf_ok": "PDF saved: {n}", "t_pdf_ko": "Export failed: {e}",
        "p_about": "About", "p_version": "Version", "p_check_update": "Check for updates", "t_up_to_date": "You are up to date ({v})", "t_update_avail": "New version available: {v}", "t_update_ko": "Update check failed: {e}", "p_download": "Download",
        "p_air": "Aircraft (fighters, attackers, bombers)", "air_naval": "Aircraft",
        "mode_title": "Choose a mode", "mode_ground": "Mixed ground RB",
        "mode_ground_desc": "Tanks, light vehicles, SPAA, with optional CAS and helicopters",
        "mode_ground_note": "Adding aircraft up to +1.0 BR is optional and can be enabled in Preferences. Matchmaking uses the highest BR in the entire lineup, including aircraft: 13.3 tanks with a 14.3 aircraft count as a 14.3 lineup.",
        "mode_naval": "Mixed naval RB", "mode_naval_desc": "Boats, destroyers, cruisers and battleships",
        "mode_inf": "Infantry", "mode_inf_desc": "Not in the game yet", "not_yet": "Not yet",
        "not_yet_toast": "Infantry mode isn't in the game yet.",
        "change_mode": "Change mode", "p_ask_mode": "Ask for the mode at startup",
    },
    "de": {
        "br_changes": "BR-Änderungen", "br_detected": "Erkannt am {d}", "see_all": "Alle anzeigen ({n})", "see_less": "Weniger anzeigen", "copy": "Lineup kopieren", "t_copied": "Lineup kopiert", "more_results": "{n} weitere Lineups: Suche verfeinern",
        "all": "Alle", "nations": "Nationen", "search": "Suchen", "refresh": "Von der API aktualisieren",
        "export": "Als PDF exportieren", "prefs": "Einstellungen", "search_ph": "Fahrzeugname",
        "loading": "Fahrzeuge werden geladen…", "load_fail": "Laden fehlgeschlagen",
        "empty": "Keine Lineups", "empty_desc": "Wähle einen anderen Filter oder eine andere Nation.",
        "n_lineups": "{n} Lineups", "n_vehicles": "{n} Fahrzeuge",
        "air_cas": "CAS-Flugzeuge", "air_heli": "Hubschrauber",
        "tag_premium": "Premium", "tag_event": "Event", "tag_pack": "Pack", "tag_market": "Marktplatz",
        "p_page": "Lineups", "p_comp": "Zusammenstellung", "p_gap": "BR-Abstand",
        "p_gap_sub": "0.4 = eine BR-Stufe, 1.0 = Matchmaking-Fenster",
        "p_slots": "Slots",
        "p_incl": "Einbeziehen", "p_prem": "Premium-, Pack- und Event-Fahrzeuge",
        "p_cas": "Flugzeuge bis zu +1,0 BR einbeziehen", "p_cas_warning": "Achtung: Ein Flugzeug über dem Boden-BR erhöht den maximalen BR der Zusammenstellung und kann zu Gefechten gegen Gegner mit höherem BR führen.", "p_heli": "Hubschrauber",
        "p_ui": "Oberfläche", "p_lang": "Sprache",
        "t_refreshed": "Daten aktualisiert", "t_slot": "Unbekannter Slot: {s}",
        "t_pdf_ok": "PDF gespeichert: {n}", "t_pdf_ko": "Export fehlgeschlagen: {e}",
        "p_about": "Über", "p_version": "Version", "p_check_update": "Nach Updates suchen", "t_up_to_date": "Sie haben die neueste Version ({v})", "t_update_avail": "Neue Version verfügbar: {v}", "t_update_ko": "Update-Prüfung fehlgeschlagen: {e}", "p_download": "Herunterladen",
        "p_air": "Flugzeuge (Jäger, Schlachtflugzeuge, Bomber)", "air_naval": "Flugzeuge",
        "mode_title": "Modus wählen", "mode_ground": "Gemischte Bodenschlacht (RB)",
        "mode_ground_desc": "Panzer, leichte Fahrzeuge, Flak, optional mit CAS und Hubschraubern",
        "mode_ground_note": "Flugzeuge bis zu +1,0 BR hinzuzufügen ist optional und kann in den Einstellungen aktiviert werden. Für das Matchmaking zählt der höchste BR der gesamten Zusammenstellung, einschließlich Flugzeugen: Panzer mit 13,3 und ein Flugzeug mit 14,3 gelten als 14,3-Lineup.",
        "mode_naval": "Gemischte Seeschlacht (RB)", "mode_naval_desc": "Boote, Zerstörer, Kreuzer und Schlachtschiffe",
        "mode_inf": "Infanterie", "mode_inf_desc": "Noch nicht im Spiel", "not_yet": "Noch nicht",
        "not_yet_toast": "Der Infanterie-Modus ist noch nicht im Spiel.",
        "change_mode": "Modus wechseln", "p_ask_mode": "Modus beim Start abfragen",
    },
    "it": {
        "br_changes": "Modifiche del BR", "br_detected": "Rilevate il {d}", "see_all": "Mostra tutto ({n})", "see_less": "Mostra meno", "copy": "Copia lineup", "t_copied": "Lineup copiato", "more_results": "Altri {n} lineup: affina la ricerca",
        "all": "Tutti", "nations": "Nazioni", "search": "Cerca", "refresh": "Aggiorna dall'API",
        "export": "Esporta in PDF", "prefs": "Preferenze", "search_ph": "Nome del veicolo",
        "loading": "Caricamento dei veicoli…", "load_fail": "Caricamento non riuscito",
        "empty": "Nessun lineup", "empty_desc": "Prova un altro filtro o un'altra nazione.",
        "n_lineups": "{n} lineup", "n_vehicles": "{n} veicoli",
        "air_cas": "Aerei CAS", "air_heli": "Elicotteri",
        "tag_premium": "Premium", "tag_event": "Evento", "tag_pack": "Pack", "tag_market": "Marketplace",
        "p_page": "Lineup", "p_comp": "Composizione", "p_gap": "Scarto di BR",
        "p_gap_sub": "0.4 = un livello di BR, 1.0 = finestra di matchmaking",
        "p_slots": "Slot",
        "p_incl": "Includi", "p_prem": "Veicoli premium, pack ed evento",
        "p_cas": "Includi aerei fino a +1,0 BR", "p_cas_warning": "Attenzione: un aereo con BR superiore a quello terrestre aumenta il BR massimo della lineup e può farti affrontare avversari con BR più alto.", "p_heli": "Elicotteri",
        "p_ui": "Interfaccia", "p_lang": "Lingua",
        "t_refreshed": "Dati aggiornati", "t_slot": "Slot sconosciuto: {s}",
        "t_pdf_ok": "PDF salvato: {n}", "t_pdf_ko": "Esportazione non riuscita: {e}",
        "p_about": "Informazioni", "p_version": "Versione", "p_check_update": "Cerca aggiornamenti", "t_up_to_date": "Sei aggiornato ({v})", "t_update_avail": "Nuova versione disponibile: {v}", "t_update_ko": "Controllo non riuscito: {e}", "p_download": "Scarica",
        "p_air": "Aerei (caccia, attaccanti, bombardieri)", "air_naval": "Aerei",
        "mode_title": "Scegli una modalità", "mode_ground": "RB terrestre misto",
        "mode_ground_desc": "Carri, veicoli leggeri, contraerea, con CAS ed elicotteri opzionali",
        "mode_ground_note": "Aggiungere aerei fino a +1,0 BR è facoltativo e si può attivare nelle Preferenze. Il matchmaking usa il BR più alto dell’intera lineup, inclusi gli aerei: carri a 13,3 con un aereo a 14,3 vengono considerati una lineup da 14,3.",
        "mode_naval": "RB navale misto", "mode_naval_desc": "Barche, cacciatorpediniere, incrociatori e corazzate",
        "mode_inf": "Fanteria", "mode_inf_desc": "Non ancora nel gioco", "not_yet": "Non ancora",
        "not_yet_toast": "La modalità fanteria non è ancora nel gioco.",
        "change_mode": "Cambia modalità", "p_ask_mode": "Chiedi la modalità all'avvio",
    },
    "es": {
        "br_changes": "Cambios de BR", "br_detected": "Detectados el {d}", "see_all": "Ver todo ({n})", "see_less": "Ver menos", "copy": "Copiar alineación", "t_copied": "Alineación copiada", "more_results": "{n} alineaciones más: afina la búsqueda",
        "all": "Todo", "nations": "Naciones", "search": "Buscar", "refresh": "Actualizar desde la API",
        "export": "Exportar a PDF", "prefs": "Preferencias", "search_ph": "Nombre del vehículo",
        "loading": "Cargando vehículos…", "load_fail": "Error al cargar",
        "empty": "Sin lineups", "empty_desc": "Prueba con otro filtro u otra nación.",
        "n_lineups": "{n} lineups", "n_vehicles": "{n} vehículos",
        "air_cas": "Aviones CAS", "air_heli": "Helicópteros",
        "tag_premium": "Premium", "tag_event": "Evento", "tag_pack": "Pack", "tag_market": "Marketplace",
        "p_page": "Lineups", "p_comp": "Composición", "p_gap": "Diferencia de BR",
        "p_gap_sub": "0.4 = un escalón de BR, 1.0 = ventana de emparejamiento",
        "p_slots": "Slots",
        "p_incl": "Incluir", "p_prem": "Vehículos premium, de pack y de evento",
        "p_cas": "Incluir aviones hasta +1,0 BR", "p_cas_warning": "Atención: un avión por encima del BR terrestre aumenta el BR máximo de la alineación y puede emparejarte contra rivales de BR superior.", "p_heli": "Helicópteros",
        "p_ui": "Interfaz", "p_lang": "Idioma",
        "t_refreshed": "Datos actualizados", "t_slot": "Slot desconocido: {s}",
        "t_pdf_ok": "PDF guardado: {n}", "t_pdf_ko": "Error al exportar: {e}",
        "p_about": "Acerca de", "p_version": "Versión", "p_check_update": "Buscar actualizaciones", "t_up_to_date": "Tienes la última versión ({v})", "t_update_avail": "Nueva versión disponible: {v}", "t_update_ko": "Error al comprobar: {e}", "p_download": "Descargar",
        "p_air": "Aviones (cazas, atacantes, bombarderos)", "air_naval": "Aviones",
        "mode_title": "Elige un modo", "mode_ground": "RB terrestre mixto",
        "mode_ground_desc": "Tanques, vehículos ligeros, antiaéreos, con CAS y helicópteros opcionales",
        "mode_ground_note": "Añadir aviones hasta +1,0 BR es opcional y se puede activar en Preferencias. El emparejamiento usa el BR más alto de toda la alineación, incluidos los aviones: tanques de 13,3 con un avión de 14,3 cuentan como una alineación de 14,3.",
        "mode_naval": "RB naval mixto", "mode_naval_desc": "Lanchas, destructores, cruceros y acorazados",
        "mode_inf": "Infantería", "mode_inf_desc": "Aún no está en el juego", "not_yet": "Aún no",
        "not_yet_toast": "El modo infantería aún no está en el juego.",
        "change_mode": "Cambiar de modo", "p_ask_mode": "Preguntar el modo al iniciar",
    },
    "ru": {
        "br_changes": "Изменения БР", "br_detected": "Обнаружены {d}", "see_all": "Показать все ({n})", "see_less": "Свернуть", "copy": "Копировать состав", "t_copied": "Состав скопирован", "more_results": "Ещё составов: {n}. Уточните поиск",
        "all": "Все", "nations": "Нации", "search": "Поиск", "refresh": "Обновить из API",
        "export": "Экспорт в PDF", "prefs": "Настройки", "search_ph": "Название техники",
        "loading": "Загрузка техники…", "load_fail": "Не удалось загрузить данные",
        "empty": "Нет составов", "empty_desc": "Выберите другой фильтр или другую нацию.",
        "n_lineups": "Составов: {n}", "n_vehicles": "Техники: {n}",
        "air_cas": "Самолёты CAS", "air_heli": "Вертолёты",
        "tag_premium": "Премиум", "tag_event": "Ивент", "tag_pack": "Набор", "tag_market": "Маркет",
        "p_page": "Составы", "p_comp": "Состав", "p_gap": "Разница БР",
        "p_gap_sub": "0.4 = одна ступень БР, 1.0 = окно подбора боёв",
        "p_slots": "Слоты",
        "p_incl": "Включать", "p_prem": "Премиумная, наборная и ивентовая техника",
        "p_cas": "Добавлять самолёты до +1,0 БР", "p_cas_warning": "Внимание: самолёт с БР выше наземной техники повышает максимальный БР всей линейки и может привести к боям с противниками более высокого БР.", "p_heli": "Вертолёты",
        "p_ui": "Интерфейс", "p_lang": "Язык",
        "t_refreshed": "Данные обновлены", "t_slot": "Неизвестный слот: {s}",
        "t_pdf_ok": "PDF сохранён: {n}", "t_pdf_ko": "Ошибка экспорта: {e}",
        "p_about": "О программе", "p_version": "Версия", "p_check_update": "Проверить обновления", "t_up_to_date": "У вас последняя версия ({v})", "t_update_avail": "Доступна новая версия: {v}", "t_update_ko": "Не удалось проверить: {e}", "p_download": "Скачать",
        "p_air": "Самолёты (истребители, штурмовики, бомбардировщики)", "air_naval": "Самолёты",
        "mode_title": "Выберите режим", "mode_ground": "Смешанные наземные РБ",
        "mode_ground_desc": "Танки, лёгкая техника, ЗСУ, по желанию штурмовики и вертолёты",
        "mode_ground_note": "Добавление самолётов до +1,0 БР — необязательная настройка, её можно включить в настройках. Подбор боя учитывает максимальный БР всей линейки, включая самолёты: танки 13,3 с самолётом 14,3 считаются линейкой 14,3.",
        "mode_naval": "Смешанные морские РБ", "mode_naval_desc": "Катера, эсминцы, крейсеры и линкоры",
        "mode_inf": "Пехота", "mode_inf_desc": "Ещё нет в игре", "not_yet": "Пока нет",
        "not_yet_toast": "Режима пехоты в игре пока нет.",
        "change_mode": "Сменить режим", "p_ask_mode": "Спрашивать режим при запуске",
    },
}
NATIONS_FR = {"usa": "États-Unis", "germany": "Allemagne", "ussr": "URSS / Russie",
              "britain": "Grande-Bretagne", "japan": "Japon", "china": "Chine", "italy": "Italie",
              "france": "France", "sweden": "Suède", "israel": "Israël"}


NATIONS_DE = {"usa": "USA", "germany": "Deutschland", "ussr": "UdSSR / Russland",
              "britain": "Großbritannien", "japan": "Japan", "china": "China", "italy": "Italien",
              "france": "Frankreich", "sweden": "Schweden", "israel": "Israel"}


NATIONS_IT = {"usa": "USA", "germany": "Germania", "ussr": "URSS / Russia", "britain": "Gran Bretagna",
              "japan": "Giappone", "china": "Cina", "italy": "Italia", "france": "Francia",
              "sweden": "Svezia", "israel": "Israele"}
NATIONS_ES = {"usa": "EE. UU.", "germany": "Alemania", "ussr": "URSS / Rusia", "britain": "Gran Bretaña",
              "japan": "Japón", "china": "China", "italy": "Italia", "france": "Francia",
              "sweden": "Suecia", "israel": "Israel"}
NATIONS_RU = {"usa": "США", "germany": "Германия", "ussr": "СССР / Россия", "britain": "Великобритания",
              "japan": "Япония", "china": "Китай", "italy": "Италия", "france": "Франция",
              "sweden": "Швеция", "israel": "Израиль"}
NATIONS_BY_LANG = {"fr": NATIONS_FR, "de": NATIONS_DE, "it": NATIONS_IT, "es": NATIONS_ES, "ru": NATIONS_RU}


def nation_label(code, lang):
    return NATIONS_BY_LANG.get(lang, {}).get(code) or br.NATION_LABELS.get(code, code)


# --------------------------------------------------------------------------- #
#  Réglages sauvegardés                                                        #
# --------------------------------------------------------------------------- #
def _config_dir():
    import os
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "wt_lineups"


SETTINGS_FILE = _config_dir() / "gui.json"
FLAGS_FILE = _config_dir() / "flags.json"


def default_lang():
    import os
    loc = (os.environ.get("LC_ALL") or os.environ.get("LANG") or "").lower()
    return next((c for c in STRINGS if c != "en" and loc.startswith(c)), "en")


def load_settings():
    try:
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_settings(data):
    try:
        SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        SETTINGS_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError as exc:
        br.log(f"[settings] {exc}")


SLOT_ORDER = {
    "ground": ["MBT", "TD", "Light", "Heavy", "SPAA", "Fighter", "CAS", "Heli"],
    "naval": ["Boat", "Barge", "Frigate", "Destroyer", "Cruiser", "Battleship", "Fighter", "CAS"],
}

# Icônes de types de véhicules affichées à côté de chaque mode (SVG symboliques dans
# packaging/icon-theme/, recolorés par le thème). Repli texte si une icône est introuvable.
MODE_ICONS = {
    "ground": ["wt-tank-symbolic", "wt-plane-symbolic", "wt-heli-symbolic"],
    "naval": ["wt-ship-symbolic", "wt-plane-symbolic"],
    "inf": ["wt-soldier-symbolic"],
}
ICON_FALLBACK = {"wt-tank-symbolic": "▣", "wt-plane-symbolic": "✈", "wt-heli-symbolic": "🚁",
                 "wt-ship-symbolic": "🚢", "wt-soldier-symbolic": "🪖"}


def fold(text):
    """Search key: ignores case, accents, spaces and punctuation ("t34" matches "T-34")."""
    decomposed = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in decomposed.casefold() if c.isalnum())


MAX_SEARCH_RESULTS = 40          # cards (and thumbnails) built for an all-nations search
MAX_CHANGES = 8                  # BR changes shown on the home page before "Show all"


def sanitize_slots(values, mode):
    """Slots valides pour ce mode (casse libre), ou les slots par défaut du mode."""
    valid = br.MODES[mode]["slot_classes"]
    out = []
    for v in values or []:
        canon = br.CLASS_CANON.get(str(v).strip().upper())
        if canon in valid:
            out.append(canon)
    return out or list(br.MODES[mode]["slots"])


# --------------------------------------------------------------------------- #
#  Drapeaux, étiquettes premium / event                                        #
# --------------------------------------------------------------------------- #
TREE_ISO = {"usa": "US", "germany": "DE", "ussr": "RU", "britain": "GB", "japan": "JP",
            "china": "CN", "italy": "IT", "france": "FR", "sweden": "SE", "israel": "IL"}
ISO_BY_NAME = {
    "greece": "GR", "greek": "GR", "hungary": "HU", "hungarian": "HU", "finland": "FI", "finnish": "FI",
    "netherlands": "NL", "dutch": "NL", "czechoslovakia": "CZ", "czech": "CZ", "slovakia": "SK",
    "slovak": "SK", "poland": "PL", "polish": "PL", "romania": "RO", "romanian": "RO",
    "bulgaria": "BG", "bulgarian": "BG", "croatia": "HR", "croatian": "HR", "yugoslavia": "RS",
    "yugoslav": "RS", "belgium": "BE", "belgian": "BE", "switzerland": "CH", "swiss": "CH",
    "canada": "CA", "canadian": "CA", "australia": "AU", "australian": "AU", "india": "IN",
    "indian": "IN", "korea": "KR", "korean": "KR", "taiwan": "TW", "taiwanese": "TW",
    "spain": "ES", "spanish": "ES", "brazil": "BR", "brazilian": "BR", "turkey": "TR",
    "turkish": "TR", "norway": "NO", "norwegian": "NO", "denmark": "DK", "danish": "DK",
    "austria": "AT", "austrian": "AT", "portugal": "PT", "portuguese": "PT", "egypt": "EG",
    "egyptian": "EG", "ukraine": "UA", "ukrainian": "UA", "malaysia": "MY", "thailand": "TH",
    "pakistan": "PK", "indonesia": "ID", "argentina": "AR", "chile": "CL", "raaf": "AU", "rcaf": "CA",
}
# Noms de pays d'arbres principaux : ne comptent que s'ils ne sont PAS le premier mot
# (ex. "..._israel" dans l'arbre USA), pour ne pas toucher aux véhicules capturés "ussr_...".
MAIN_NAMES = {"usa": "US", "germany": "DE", "ussr": "RU", "russia": "RU", "britain": "GB",
              "japan": "JP", "china": "CN", "italy": "IT", "france": "FR", "sweden": "SE", "israel": "IL"}


# Codes pays courts reconnus UNIQUEMENT en dernier mot de l'identifiant (cv_9035_nl).
# Liste volontairement courte : on n'ajoute un code que s'il est confirmé par --prefixes.
SHORT_SUFFIX = {"nl": "NL"}


def flag_emoji(iso):
    if not iso or len(iso) != 2:
        return ""
    return "".join(chr(0x1F1E6 + ord(c) - 65) for c in iso.upper())


def load_flag_overrides():
    try:
        data = json.loads(FLAGS_FILE.read_text(encoding="utf-8"))
        return {str(k): str(v).upper() for k, v in data.items()} if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def origin_iso(raw, tree, overrides):
    """Code pays ISO du véhicule (sous-arbre compris), à défaut celui de l'arbre.
    L'API met le pays d'origine en suffixe de l'identifiant (a_7e_greece, f_5e_switzerland…)."""
    uid = str(raw.get("identifier") or "")
    for key, iso in overrides.items():
        if uid == key or (key.endswith("_") and uid.startswith(key)):
            return iso
    home = TREE_ISO.get(tree)
    toks = uid.lower().split("_")
    for i, tok in enumerate(toks):
        iso = ISO_BY_NAME.get(tok) or (MAIN_NAMES.get(tok) if i > 0 else None)
        if iso and iso != home:
            return iso
    if len(toks) > 1 and toks[-1] in SHORT_SUFFIX and SHORT_SUFFIX[toks[-1]] != home:
        return SHORT_SUFFIX[toks[-1]]
    return home


def vehicle_tag(raw):
    """'event' | 'pack' | 'market' | 'premium' | None, d'après les drapeaux bruts de l'API."""
    if raw.get("event"):
        return "event"
    if raw.get("is_pack"):
        return "pack"
    if raw.get("on_marketplace"):
        return "market"
    if raw.get("is_premium"):
        return "premium"
    return None


def diagnose_flags():
    """python3 br_lineups_gui.py --prefixes : montre ce que l'API donne pour les sous-arbres."""
    raws = br.load_vehicles(False)
    overrides = load_flag_overrides()
    print("Champs d'un véhicule :", ", ".join(sorted(raws[0].keys())))
    per = defaultdict(lambda: defaultdict(int))
    odd = []
    for r in raws:
        raw_c = str(r.get("country") or "").lower().replace(" ", "")
        tree = br.COUNTRY_ALIASES.get(raw_c, raw_c)
        per[tree][str(r.get("identifier") or "").split("_")[0]] += 1
        iso = origin_iso(r, tree, overrides)
        if iso != TREE_ISO.get(tree):
            odd.append((tree, r.get("identifier"), iso))
    print("\nPréfixes d'identifiant par arbre (préfixe×nombre) :")
    for tree, d in sorted(per.items(), key=lambda x: str(x[0])):
        print(f"  {tree}: " + ", ".join(f"{p}×{n}" for p, n in sorted(d.items(), key=lambda x: -x[1])[:12]))
    print(f"\n{len(odd)} véhicules dont le drapeau diffère de leur arbre :")
    for tree, uid, iso in odd[:80]:
        print(f"  {tree:8} {uid}  ->  {iso}")
    if len(odd) > 80:
        print(f"  … et {len(odd) - 80} autres")
    ends = defaultdict(list)
    for r in raws:
        uid = str(r.get("identifier") or "")
        toks = uid.lower().split("_")
        if len(toks) > 1 and 2 <= len(toks[-1]) <= 3 and toks[-1] not in SHORT_SUFFIX \
                and not toks[-1].isdigit() and toks[-1] not in ISO_BY_NAME:
            ends[toks[-1]].append(uid)
    print("\nDerniers mots de 2-3 lettres (candidats à SHORT_SUFFIX si ce sont des codes pays) :")
    for tok, ids in sorted(ends.items(), key=lambda x: -len(x[1]))[:40]:
        print(f"  _{tok}×{len(ids)}  ex. {', '.join(ids[:2])}")
    print(f"\nCorrections manuelles : {FLAGS_FILE}")


if __name__ == "__main__" and "--version" in sys.argv:
    print(f"wt-br-lineups {br.__version__}")
    sys.exit(0)

if __name__ == "__main__" and "--prefixes" in sys.argv:
    diagnose_flags()
    sys.exit(0)

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Graphene", "1.0")
gi.require_version("Gsk", "4.0")
from gi.repository import Adw, Gdk, GObject, Gio, GLib, Graphene, Gsk, Gtk, Pango  # noqa: E402


class Thumb(Gtk.Widget):
    """Vignette de taille fixe : l'image est mise à l'échelle (ratio conservé) et ne
    peut jamais agrandir la carte, contrairement à Gtk.Picture qui impose sa taille native."""
    __gtype_name__ = "WtThumb"

    def __init__(self, w, h):
        super().__init__()
        self._w, self._h, self._tex = w, h, None

    def set_file(self, path):
        self._tex = Gdk.Texture.new_from_filename(str(path))
        self.queue_draw()

    def do_measure(self, orientation, for_size):
        size = self._w if orientation == Gtk.Orientation.HORIZONTAL else self._h
        return size, size, -1, -1

    def do_snapshot(self, snapshot):
        if self._tex is None:
            return
        W, H = self.get_width(), self.get_height()
        tw, th = self._tex.get_width(), self._tex.get_height()
        if not (W and H and tw and th):
            return
        k = min(W / tw, H / th)
        dw, dh = tw * k, th * k
        rect = Graphene.Rect().init((W - dw) / 2, (H - dh) / 2, dw, dh)
        snapshot.append_scaled_texture(self._tex, Gsk.ScalingFilter.TRILINEAR, rect)


CSS = b"""
.br-badge { background: @accent_bg_color; color: @accent_fg_color;
            border-radius: 6px; padding: 1px 6px; margin: 5px;
            font-weight: bold; font-size: small; }
.vclass { font-size: small; }
.lineup-title { font-weight: bold; font-size: 15pt; }
.flag-emoji { font-size: 15pt; }
.flag-pill { background: rgba(0,0,0,0.45); border-radius: 6px; padding: 0 5px; margin: 5px;
             font-size: 12pt; }
.flag-inline { font-size: 11pt; }
.tag { border-radius: 6px; padding: 1px 6px; margin: 5px; font-weight: bold; font-size: x-small; }
.tag-premium { background: @yellow_3; color: rgba(0,0,0,0.8); }
.tag-event { background: @purple_3; color: white; }
.tag-pack { background: @blue_3; color: white; }
.tag-market { background: @green_4; color: white; }
"""


# --------------------------------------------------------------------------- #
#  Images                                                                      #
# --------------------------------------------------------------------------- #
def extract_image_url(raw):
    imgs = raw.get("images")
    url = None
    if isinstance(imgs, dict):
        for k in IMAGE_KEYS:
            if isinstance(imgs.get(k), str) and imgs[k]:
                url = imgs[k]
                break
    elif isinstance(imgs, str):
        url = imgs
    if not url:
        for k in IMAGE_KEYS:
            if isinstance(raw.get(k), str) and raw[k]:
                url = raw[k]
                break
    if url and url.startswith("/"):
        url = br.API_BASE + url
    return url


def image_path(vid, url):
    ext = Path(url.split("?")[0]).suffix or ".png"
    return IMG_DIR / f"{vid}{ext}"


def fetch_image(vid, url):
    """Télécharge (si besoin) et renvoie le chemin local, ou None en cas d'échec."""
    path = image_path(vid, url)
    if path.exists() and path.stat().st_size > 0:
        return path
    try:
        IMG_DIR.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": f"br_lineups_gui/{br.__version__}"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(path)
        time.sleep(IMG_DELAY)
        return path
    except Exception as exc:
        br.log(f"[img] {vid}: {exc}")
        return None


def air_companions(vehicles, lineup, opts):
    """Avions / hélicoptères jouables avec ce lineup (même fenêtre de BR),
    sous forme [(clé_titre, [véhicules])], liste complète triée par BR décroissant.
    Terrestre : CAS (BR terrestre) et hélicoptères. Naval : avions seulement, avec leur BR aérien
    (br_lineups.NAVAL_AIR_BR_KEY). Vide si l'option est désactivée."""
    naval = getattr(opts, "mode", "ground") == "naval"
    top, gap = lineup["top_br"], opts.br_gap
    taken = {v["id"] for v in lineup["vehicles"]}
    specs = ((("air_naval", br.CAS_CLASSES, opts.cas),) if naval else
             (("air_cas", br.CAS_CLASSES, opts.cas), ("air_heli", br.HELI_CLASSES, opts.heli)))
    groups = []
    for key, classes, enabled in specs:
        if not enabled:
            continue
        pool = []
        for v in vehicles:
            b = v.get("br_air") if naval else v["br"]
            if (v["country"] == lineup["country"] and not v["blacklisted"] and b is not None
                    and v["class"] in classes and v["id"] not in taken
                    and top - gap - 1e-9 <= b <= top + 1e-9
                    and (opts.include_premium or not v["premium"])):
                pool.append({**v, "br": b} if naval else v)      # "br" = BR affiché sur la carte
        pool.sort(key=lambda v: (-v["br"], v["id"]))
        if pool:
            groups.append((key, pool))
    return groups


def register_icon_paths():
    """Rend les icônes du dépôt (packaging/icon-theme) visibles sans installation."""
    theme = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
    here = Path(__file__).resolve().parent
    for d in (here / "packaging" / "icon-theme", here / "icon-theme"):
        if d.is_dir():
            theme.add_search_path(str(d))


# --------------------------------------------------------------------------- #
#  Fenêtre principale                                                          #
# --------------------------------------------------------------------------- #
class MainWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Lineups RB", default_width=1200, default_height=780)
        saved = load_settings()
        self.lang = saved.get("lang") if saved.get("lang") in STRINGS else default_lang()
        self.vehicles = []
        self.image_urls = {}
        self.tags = {}                     # id -> 'event' | 'pack' | 'market' | 'premium'
        self.flags = {}                    # id -> emoji drapeau d'origine
        self.lineups = []
        self.nation = None
        self.band = None
        self.query = ""
        self.gen = 0                       # invalide les callbacks d'images périmés
        self.pool = ThreadPoolExecutor(max_workers=3)

        # Un jeu de slots par mode ("slots" = ancien réglage, c'était le mode terrestre).
        self.slots_by_mode = {
            m: sanitize_slots(saved.get(f"slots_{m}", saved.get("slots") if m == "ground" else None), m)
            for m in br.MODES}
        self.ask_mode = bool(saved.get("ask_mode", True))
        self.last_mode = saved.get("mode") if saved.get("mode") in br.MODES else "ground"
        self.mode = None if self.ask_mode else self.last_mode      # None = écran de choix affiché
        self.data_ready = False
        # Avions : réglage séparé par mode ("cas" = ancien réglage terrestre ; naval activé par défaut).
        self.cas_by_mode = {"ground": bool(saved.get("cas", False)), "naval": bool(saved.get("cas_naval", True))}
        self.opts = argparse.Namespace(
            country="all", br=None, range=None, mode=self.last_mode,
            br_gap=float(saved.get("br_gap", 0.4)), slots=list(self.slots_by_mode[self.last_mode]),
            min_vehicles=3,
            include_premium=bool(saved.get("include_premium", False)),
            cas=self.cas_by_mode[self.last_mode], heli=bool(saved.get("heli", False)),
            air_br_allowance=1.0, update=False)

        self._build_ui()
        self._add_shortcuts()
        self.reload(force=False)

    def t(self, key, **kw):
        s = STRINGS[self.lang].get(key, key)
        return s.format(**kw) if kw else s

    @property
    def cur_mode(self):
        return self.mode or self.last_mode

    def _mode_title(self):
        return self.t("mode_" + self.cur_mode)

    def _save(self):
        save_settings({"lang": self.lang, "br_gap": self.opts.br_gap, "mode": self.cur_mode,
                       "ask_mode": self.ask_mode,
                       **{f"slots_{m}": v for m, v in self.slots_by_mode.items()},
                       "include_premium": self.opts.include_premium,
                       "cas": self.cas_by_mode["ground"], "cas_naval": self.cas_by_mode["naval"],
                       "heli": self.opts.heli})

    # -- UI ------------------------------------------------------------------
    def _build_ui(self):
        self.band, self.query = None, ""
        self.toasts = Adw.ToastOverlay()
        self.set_content(self.toasts)

        split = Adw.NavigationSplitView(min_sidebar_width=170, max_sidebar_width=210)
        self.toasts.set_child(split)

        # sidebar
        self.nation_list = Gtk.ListBox(css_classes=["navigation-sidebar"])
        self.nation_list.connect("row-selected", self._on_nation_selected)
        self.nation_list.connect("row-activated", self._on_nation_activated)
        side_scroll = Gtk.ScrolledWindow(child=self.nation_list, vexpand=True)
        side_tb = Adw.ToolbarView(content=side_scroll)
        side_tb.add_top_bar(Adw.HeaderBar(title_widget=Adw.WindowTitle(title=self.t("nations"), subtitle="")))
        split.set_sidebar(Adw.NavigationPage(child=side_tb, title=self.t("nations")))

        # content header
        header = Adw.HeaderBar()
        mode_btn = Gtk.Button(icon_name="go-home-symbolic", tooltip_text=self.t("change_mode"))
        mode_btn.connect("clicked", lambda *_: self._show_modes())
        header.pack_start(mode_btn)
        self.search_btn = Gtk.ToggleButton(icon_name="system-search-symbolic", tooltip_text=self.t("search"))
        header.pack_start(self.search_btn)
        refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=self.t("refresh"))
        refresh.connect("clicked", lambda *_: self.reload(force=True))
        header.pack_end(refresh)
        pdf = Gtk.Button(icon_name="document-save-symbolic", tooltip_text=self.t("export"))
        pdf.connect("clicked", self._on_export_pdf)
        header.pack_end(pdf)
        prefs = Gtk.Button(icon_name="emblem-system-symbolic", tooltip_text=self.t("prefs"))
        prefs.connect("clicked", self._on_prefs)
        header.pack_end(prefs)

        self.search_btn.set_tooltip_text(self.t("search") + " (Ctrl+F)")
        refresh.set_tooltip_text(self.t("refresh") + " (Ctrl+R)")
        pdf.set_tooltip_text(self.t("export") + " (Ctrl+E)")
        mode_btn.set_tooltip_text(self.t("change_mode") + " (Ctrl+M)")

        # search bar
        self.entry = Gtk.SearchEntry(placeholder_text=self.t("search_ph"), hexpand=True)
        self.entry.connect("search-changed", self._on_search)
        self.search_bar = Gtk.SearchBar(child=self.entry)
        self.search_bar.connect_entry(self.entry)
        self.search_btn.bind_property("active", self.search_bar, "search-mode-enabled",
                                      GObject.BindingFlags.BIDIRECTIONAL | GObject.BindingFlags.SYNC_CREATE)

        # band chips
        chips = Gtk.Box(css_classes=["linked"], halign=Gtk.Align.START, margin_start=16, margin_top=10)
        first = None
        for label, rng in BANDS:
            b = Gtk.ToggleButton(label=self.t("all") if label == "all" else label)
            if first is None:
                first = b
                b.set_active(True)
            else:
                b.set_group(first)
            b.connect("toggled", self._on_band, rng)
            chips.append(b)
        chip_scroll = Gtk.ScrolledWindow(child=chips, vscrollbar_policy=Gtk.PolicyType.NEVER,
                                         hscrollbar_policy=Gtk.PolicyType.AUTOMATIC)

        # lineup area
        self.content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18,
                                   margin_start=16, margin_end=16, margin_top=12, margin_bottom=16)
        self.scroll = Gtk.ScrolledWindow(child=self.content_box, vexpand=True)

        loading = Adw.StatusPage(title=self.t("loading"),
                                 child=Gtk.Spinner(spinning=True, width_request=32, height_request=32))
        self.error_page = Adw.StatusPage(icon_name="dialog-warning-symbolic", title=self.t("load_fail"))
        self.empty_page = Adw.StatusPage(icon_name="edit-find-symbolic", title=self.t("empty"),
                                         description=self.t("empty_desc"))

        self.stack = Gtk.Stack()
        self.stack.add_named(loading, "loading")
        self.stack.add_named(self.error_page, "error")
        self.stack.add_named(self.empty_page, "empty")
        self.stack.add_named(self.scroll, "content")
        self.stack.add_named(self._build_modes_page(), "modes")
        self.stack.set_visible_child_name("modes" if self.mode is None else "loading")

        main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        main.append(self.search_bar)
        main.append(chip_scroll)
        main.append(self.stack)
        self.stack.set_vexpand(True)

        self.title_widget = Adw.WindowTitle(title=self._mode_title() if self.mode else "Lineups RB", subtitle="")
        header.set_title_widget(self.title_widget)
        tb = Adw.ToolbarView(content=main)
        tb.add_top_bar(header)
        split.set_content(Adw.NavigationPage(child=tb, title="Lineups"))

    # -- choix du mode -------------------------------------------------------
    def _build_modes_page(self):
        lb = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        for mode, ready in (("ground", True), ("naval", True), ("inf", False)):
            row = Adw.ActionRow(title=self.t("mode_" + mode), subtitle=self.t(f"mode_{mode}_desc"),
                                activatable=True)
            row.add_suffix(self._mode_icons(mode))
            if ready:
                row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
                row.connect("activated", lambda _r, m=mode: self._choose_mode(m))
            else:                                   # infanterie : pas encore dans le jeu
                row.add_suffix(Gtk.Label(label=self.t("not_yet"), css_classes=["tag", "tag-premium"],
                                         valign=Gtk.Align.CENTER))
                row.add_css_class("dim-label")
                row.connect("activated", lambda *_: self._toast(self.t("not_yet_toast")))
            lb.append(row)
        note = Gtk.Label(label=self.t("mode_ground_note"), xalign=0, wrap=True,
                         selectable=True, css_classes=["dim-label"])
        note.set_margin_top(12)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        content.append(lb)
        content.append(note)
        self.changes_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=18)
        content.append(self.changes_box)
        self._fill_changes()
        return Adw.StatusPage(title=self.t("mode_title"),
                              child=Adw.Clamp(maximum_size=560, child=content))

    # -- changements de BR (accueil) -----------------------------------------
    def _fill_changes(self):
        """Dernier lot de changements de BR ; rien tant qu'aucun changement n'a été détecté."""
        while (c := self.changes_box.get_first_child()):
            self.changes_box.remove(c)
        data = br.load_br_changes()
        if not data:
            return
        day = "/".join(reversed(data["date"].split("-")))
        codes = [c for c in br.COUNTRIES if any(x["country"] == c for x in data["changes"])]

        head = Gtk.Box(spacing=8)
        titles = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
        titles.append(Gtk.Label(label=self.t("br_changes"), xalign=0, css_classes=["title-4"]))
        titles.append(Gtk.Label(label=self.t("br_detected", d=day), xalign=0, css_classes=["dim-label"]))
        head.append(titles)
        pick = Gtk.DropDown.new_from_strings(
            [self.t("all")] + [nation_label(c, self.lang) for c in codes])
        pick.set_valign(Gtk.Align.CENTER)
        head.append(pick)
        rows = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        more = Gtk.Button(halign=Gtk.Align.CENTER, css_classes=["flat"])
        for w in (head, rows, more):
            self.changes_box.append(w)
        expanded = [False]

        def show(*_):
            i = pick.get_selected()
            items = [x for x in data["changes"] if i == 0 or x["country"] == codes[i - 1]]
            while (c := rows.get_first_child()):
                rows.remove(c)
            for x in items if expanded[0] else items[:MAX_CHANGES]:
                up = x["new"] > x["old"]
                row = Adw.ActionRow(title=x["name"], use_markup=False,
                                    subtitle=f"{nation_label(x['country'], self.lang)} · {x['class']}")
                row.add_prefix(Gtk.Label(label="▲" if up else "▼",
                                         css_classes=["error" if up else "success"]))
                row.add_suffix(Gtk.Label(label=f"{x['old']:g} → {x['new']:g}", css_classes=["numeric"]))
                rows.append(row)
            more.set_visible(len(items) > MAX_CHANGES)
            more.set_label(self.t("see_less") if expanded[0] else self.t("see_all", n=len(items)))

        def toggle(*_):
            expanded[0] = not expanded[0]
            show()

        pick.connect("notify::selected", show)
        more.connect("clicked", toggle)
        show()

    # -- raccourcis clavier --------------------------------------------------
    def _add_shortcuts(self):
        def browsing():
            return self.mode is not None and self.data_ready and \
                self.stack.get_visible_child_name() in ("content", "empty")

        def search():
            if browsing():
                self.search_btn.set_active(not self.search_btn.get_active())
                if self.search_btn.get_active():
                    self.entry.grab_focus()

        def export():
            if browsing():
                self._on_export_pdf()

        ctrl = Gtk.ShortcutController(scope=Gtk.ShortcutScope.GLOBAL)
        for keys, action in (("<Control>f", search), ("<Control>r|F5", lambda: self.reload(force=True)),
                             ("<Control>e", export), ("<Control>m", self._show_modes)):
            ctrl.add_shortcut(Gtk.Shortcut.new(
                Gtk.ShortcutTrigger.parse_string(keys),
                Gtk.CallbackAction.new(lambda _w, _a, f=action: f() or True)))
        self.add_controller(ctrl)

    def _mode_icons(self, mode):
        """Rangée d'icônes de types de véhicules (char, avion, hélico…) d'un mode."""
        box = Gtk.Box(spacing=10, valign=Gtk.Align.CENTER, margin_end=4)
        theme = Gtk.IconTheme.get_for_display(self.get_display())
        for name in MODE_ICONS[mode]:
            if theme.has_icon(name):
                box.append(Gtk.Image(icon_name=name, pixel_size=24))
            else:                                   # icône introuvable : repli en texte
                box.append(Gtk.Label(label=ICON_FALLBACK.get(name, "•"), css_classes=["title-3"]))
        return box

    def _show_modes(self):
        self.stack.set_visible_child_name("modes")

    def _choose_mode(self, mode):
        self.mode = self.last_mode = mode
        self.opts.mode = mode
        self.opts.slots = list(self.slots_by_mode[mode])
        self.opts.cas = self.cas_by_mode[mode]
        self.nation = None
        self.title_widget.set_title(self._mode_title())
        self._save()
        if self.data_ready:
            self._regenerate()
        else:
            self.stack.set_visible_child_name("loading")      # _loaded() prendra le relais

    def _refresh_view(self):
        """Après reconstruction de l'interface (changement de langue)."""
        if self.mode is not None and self.data_ready:
            self._fill_sidebar()

    # -- chargement ----------------------------------------------------------
    def reload(self, force):
        if self.mode is not None:
            self.stack.set_visible_child_name("loading")

        def work():
            try:
                self.opts.update = force
                vehicles, raws = br.load_and_normalize(self.opts)
                overrides = load_flag_overrides()
                urls, tags, flags = {}, {}, {}
                for v, r in zip(vehicles, raws):
                    u = extract_image_url(r)
                    if u:
                        urls[v["id"]] = u
                    tag = vehicle_tag(r)
                    if tag:
                        tags[v["id"]] = tag
                    flags[v["id"]] = flag_emoji(origin_iso(r, v["country"], overrides))
                GLib.idle_add(self._loaded, vehicles, urls, tags, flags, force)
            except Exception as exc:
                GLib.idle_add(self._failed, str(exc))

        threading.Thread(target=work, daemon=True).start()

    def _failed(self, msg):
        self.error_page.set_description(msg)
        self.stack.set_visible_child_name("error")
        return False

    def _loaded(self, vehicles, urls, tags, flags, forced):
        self.vehicles, self.image_urls, self.tags, self.flags = vehicles, urls, tags, flags
        self.data_ready = True
        self._fill_changes()
        if forced:
            self._toast(self.t("t_refreshed"))
        if self.mode is not None:                   # sinon l'écran de choix reste affiché
            self._regenerate()
        return False

    def _regenerate(self):
        if self.mode is None or not self.data_ready:
            return
        self.stack.set_visible_child_name("loading")

        def work():
            try:
                lineups = br.generate_lineups(self.vehicles, self.opts)
                GLib.idle_add(self._regenerated, lineups)
            except Exception as exc:
                GLib.idle_add(self._failed, str(exc))

        threading.Thread(target=work, daemon=True).start()

    def _regenerated(self, lineups):
        self.lineups = lineups
        self._fill_sidebar()
        return False

    # -- sidebar -------------------------------------------------------------
    def _fill_sidebar(self):
        keep = self.nation
        while (c := self.nation_list.get_first_child()):
            self.nation_list.remove(c)
        counts = {}
        for l in self.lineups:
            counts[l["country"]] = counts.get(l["country"], 0) + 1
        select_row = None
        for ctry in br.COUNTRIES:
            if ctry not in counts:
                continue
            row = Adw.ActionRow(title=nation_label(ctry, self.lang))
            row.nation = ctry
            row.add_prefix(Gtk.Label(label=flag_emoji(TREE_ISO.get(ctry)), css_classes=["flag-emoji"]))
            row.add_suffix(Gtk.Label(label=str(counts[ctry]), css_classes=["dim-label"]))
            self.nation_list.append(row)
            if select_row is None or ctry == keep:
                select_row = row
        self.title_widget.set_subtitle(self.t("n_lineups", n=len(self.lineups)))
        if select_row is None:
            self.nation = None
            self.stack.set_visible_child_name("empty")
        else:
            self.nation_list.select_row(select_row)

    def _on_nation_selected(self, _lb, row):
        if row is None:
            return
        self.nation = row.nation
        self.render()

    def _on_band(self, btn, rng):
        if btn.get_active():
            self.band = rng
            self.render()

    def _on_nation_activated(self, _lb, _row):
        """Clic sur une nation pendant une recherche : on quitte la recherche."""
        if self.query:
            self.entry.set_text("")
            self.query = ""
            self.render()

    def _on_search(self, entry):
        self.query = fold(entry.get_text())
        self.render()

    # -- rendu des lineups ----------------------------------------------------
    def render(self):
        if not self.nation:
            return
        self.gen += 1
        gen = self.gen
        while (c := self.content_box.get_first_child()):
            self.content_box.remove(c)

        # Une recherche porte sur toutes les nations, sinon seule la nation choisie est affichée.
        order = {c: i for i, c in enumerate(br.COUNTRIES)}
        matches = [l for l in self.lineups
                   if (self.query or l["country"] == self.nation)
                   and (not self.band or self.band[0] <= l["top_br"] <= self.band[1])
                   and (not self.query or any(self.query in fold(v["name"]) for v in l["vehicles"]))]
        matches.sort(key=lambda l: (order.get(l["country"], 99), -l["top_br"]))
        shown = matches[:MAX_SEARCH_RESULTS] if self.query else matches
        country = None
        for l in shown:
            if self.query and l["country"] != country:
                country = l["country"]
                self.content_box.append(Gtk.Label(label=nation_label(country, self.lang), xalign=0,
                                                  css_classes=["title-2"]))
            self.content_box.append(self._lineup_widget(l, gen))
        if len(matches) > len(shown):
            self.content_box.append(Gtk.Label(label=self.t("more_results", n=len(matches) - len(shown)),
                                              css_classes=["dim-label"]))
        self.stack.set_visible_child_name("content" if shown else "empty")
        self.scroll.get_vadjustment().set_value(0)

    def _lineup_widget(self, lineup, gen):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        head = Gtk.Box(spacing=8)
        head.append(Gtk.Label(label=f"Top BR {br.br_label(lineup)}", css_classes=["lineup-title"]))
        head.append(Gtk.Label(label=self.t("n_vehicles", n=len(lineup["vehicles"])),
                              css_classes=["dim-label"], valign=Gtk.Align.END))
        copy = Gtk.Button(icon_name="edit-copy-symbolic", tooltip_text=self.t("copy"),
                          css_classes=["flat"])
        copy.connect("clicked", lambda *_: self._copy_lineup(lineup))
        head.append(copy)
        box.append(head)

        body = Gtk.Box(spacing=18, halign=Gtk.Align.START)
        flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True,
                           min_children_per_line=1, max_children_per_line=2,
                           column_spacing=8, row_spacing=8,
                           halign=Gtk.Align.START, valign=Gtk.Align.START, hexpand=False)
        for v in lineup["vehicles"]:
            flow.append(self._vehicle_row(v, gen))
        body.append(flow)

        air = air_companions(self.vehicles, lineup, self.opts)
        if air:
            body.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
            body.append(self._air_column(air, gen))
        box.append(body)
        return box

    def _copy_lineup(self, lineup):
        text = br.lineup_text(lineup, nation_label(lineup["country"], self.lang))
        self.get_clipboard().set_content(Gdk.ContentProvider.new_for_value(text))
        self._toast(self.t("t_copied"))

    def _thumb(self, v, gen):
        """Pile placeholder -> image, remplie en arrière-plan. Renvoie le widget."""
        thumb = Thumb(THUMB_W, THUMB_H)
        ph = Gtk.Image(icon_name="image-x-generic-symbolic", pixel_size=24,
                       width_request=THUMB_W, height_request=THUMB_H, css_classes=["dim-label"])
        stack = Gtk.Stack()
        stack.add_named(ph, "ph")
        stack.add_named(thumb, "pic")
        url = self.image_urls.get(v["id"])
        if url:
            cached = image_path(v["id"], url)
            if cached.exists() and cached.stat().st_size > 0:
                self._show_image(stack, thumb, cached, gen)
            else:
                fut = self.pool.submit(fetch_image, v["id"], url)
                fut.add_done_callback(
                    lambda f, s=stack, p=thumb: GLib.idle_add(self._image_ready, s, p, f.result(), gen))
        return stack

    def _tag_label(self, v, **kw):
        tag = self.tags.get(v["id"])
        if not tag and v["premium"]:
            tag = "premium"
        if not tag:
            return None
        return Gtk.Label(label=self.t("tag_" + tag), css_classes=["tag", "tag-" + tag], **kw)

    def _vehicle_row(self, v, gen):
        """Image à gauche ; à droite le nom, drapeau + classe, puis BR et étiquette."""
        row = Gtk.Box(spacing=8, css_classes=["card"], width_request=ROW_W,
                      halign=Gtk.Align.START, valign=Gtk.Align.START)
        row.set_overflow(Gtk.Overflow.HIDDEN)
        row.append(self._thumb(v, gen))

        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, hexpand=True)
        nl = Gtk.Label(label=v["name"], xalign=0, ellipsize=Pango.EllipsizeMode.END,
                       max_width_chars=15, tooltip_text=v["name"])
        nl.add_css_class("heading")
        info.append(nl)
        line = Gtk.Box(spacing=6)
        flag = self.flags.get(v["id"])
        if flag:
            line.append(Gtk.Label(label=flag, css_classes=["flag-inline"]))
        line.append(Gtk.Label(label=v["class"] or "?", css_classes=["dim-label", "vclass"]))
        info.append(line)
        row.append(info)

        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER,
                        halign=Gtk.Align.END)
        right.append(Gtk.Label(label=f"{v['br']:g}", css_classes=["br-badge"], halign=Gtk.Align.END))
        tag = self._tag_label(v, halign=Gtk.Align.END)
        if tag:
            right.append(tag)
        row.append(right)
        return row

    def _air_column(self, groups, gen):
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6,
                      valign=Gtk.Align.START, width_request=ROW_W)
        for i, (key, items) in enumerate(groups):
            col.append(Gtk.Label(label=self.t(key), xalign=0, margin_top=0 if i == 0 else 8,
                                 css_classes=["heading"]))
            for v in items:
                col.append(self._vehicle_row(v, gen))
        return col

    def _image_ready(self, stack, pic, path, gen):
        if path is not None and gen == self.gen:
            self._show_image(stack, pic, path, gen)
        return False

    @staticmethod
    def _show_image(stack, pic, path, _gen):
        try:
            pic.set_file(path)
            stack.set_visible_child_name("pic")
        except Exception as exc:
            br.log(f"[img] affichage impossible: {exc}")

    # -- préférences ---------------------------------------------------------
    def _on_prefs(self, *_):
        win = Adw.PreferencesWindow(transient_for=self, modal=True, title=self.t("prefs"))
        page = Adw.PreferencesPage(title=self.t("p_page"), icon_name="emblem-system-symbolic")
        win.add(page)

        grp_about = Adw.PreferencesGroup(title=self.t("p_about"))
        page.add(grp_about)
        ver_row = Adw.ActionRow(title=f"{self.t('p_version')} {br.__version__}")
        upd_btn = Gtk.Button(label=self.t("p_check_update"), valign=Gtk.Align.CENTER)
        if not br.PACKAGED:                       # distribution packages are updated by the package manager
            ver_row.add_suffix(upd_btn)
        grp_about.add(ver_row)
        release_url = {}

        def on_update_clicked(*_):
            if release_url:                       # a newer release was found: open its page
                Gio.AppInfo.launch_default_for_uri(release_url["url"], None)
                return
            upd_btn.set_sensitive(False)
            ver_row.set_subtitle(self.t("loading"))

            def work():
                try:
                    res = br.check_for_update()
                except RuntimeError as exc:
                    GLib.idle_add(done, None, str(exc))
                else:
                    GLib.idle_add(done, res, None)

            threading.Thread(target=work, daemon=True).start()

        def done(res, err):
            upd_btn.set_sensitive(True)
            if err:
                msg = self.t("t_update_ko", e=err)
            elif res["newer"]:
                msg = self.t("t_update_avail", v=res["latest"])
                release_url["url"] = res["url"]
                upd_btn.set_label(self.t("p_download"))
                upd_btn.add_css_class("suggested-action")
            else:
                msg = self.t("t_up_to_date", v=res["current"])
            ver_row.set_subtitle(msg)
            return False

        upd_btn.connect("clicked", on_update_clicked)

        grp_ui = Adw.PreferencesGroup(title=self.t("p_ui"))
        page.add(grp_ui)
        codes = list(LANG_NAMES)
        lang_row = Adw.ComboRow(title=self.t("p_lang"),
                                model=Gtk.StringList.new([LANG_NAMES[c] for c in codes]))
        lang_row.set_selected(codes.index(self.lang))
        grp_ui.add(lang_row)
        sw_ask = Adw.SwitchRow(title=self.t("p_ask_mode"), active=self.ask_mode)
        grp_ui.add(sw_ask)

        mode = self.cur_mode
        valid = br.MODES[mode]["slot_classes"]
        grp = Adw.PreferencesGroup(title=self.t("p_comp"), description=", ".join(SLOT_ORDER[mode]))
        page.add(grp)
        gap = Adw.SpinRow.new_with_range(0.0, 2.0, 0.1)
        gap.set_title(self.t("p_gap"))
        gap.set_subtitle(self.t("p_gap_sub"))
        gap.set_digits(1)
        gap.set_value(self.opts.br_gap)
        grp.add(gap)

        slots = Adw.EntryRow(title=self.t("p_slots"))
        slots.set_text(",".join(self.slots_by_mode[mode]))
        grp.add(slots)

        grp2 = Adw.PreferencesGroup(title=self.t("p_incl"))
        page.add(grp2)
        sw_prem = Adw.SwitchRow(title=self.t("p_prem"), active=self.opts.include_premium)
        sw_cas = Adw.SwitchRow(title=self.t("p_air" if mode == "naval" else "p_cas"),
                               subtitle=None if mode == "naval" else self.t("p_cas_warning"),
                               active=self.opts.cas)
        sw_heli = Adw.SwitchRow(title=self.t("p_heli"), active=self.opts.heli)
        for r in (sw_prem, sw_cas, sw_heli):
            grp2.add(r)
        sw_heli.set_sensitive(mode == "ground")     # pas d'hélicoptères en naval

        def on_close(_w):
            parsed = []
            for s in slots.get_text().split(","):
                s = s.strip()
                if not s:
                    continue
                canon = br.CLASS_CANON.get(s.upper())
                if canon is None or canon not in valid:
                    self._toast(self.t("t_slot", s=s))
                    return False
                parsed.append(canon)
            new = (round(gap.get_value(), 1), parsed or list(br.MODES[mode]["slots"]),
                   sw_prem.get_active(), sw_cas.get_active(), sw_heli.get_active())
            old = (self.opts.br_gap, self.slots_by_mode[mode], self.opts.include_premium,
                   self.opts.cas, self.opts.heli)
            new_lang = codes[lang_row.get_selected()]
            changed = new != old
            if changed:
                (self.opts.br_gap, self.slots_by_mode[mode], self.opts.include_premium,
                 self.opts.cas, self.opts.heli) = new
                self.opts.slots = list(self.slots_by_mode[mode])
                self.cas_by_mode[mode] = self.opts.cas
            self.ask_mode = sw_ask.get_active()
            if new_lang != self.lang:
                self.lang = new_lang
                self._build_ui()                      # retraduit toute l'interface
                self._refresh_view()
            self._save()
            if changed:
                self._regenerate()
            return False

        win.connect("close-request", on_close)
        win.present()

    def _toast(self, text):
        self.toasts.add_toast(Adw.Toast(title=text))
        return False

    # -- export PDF ----------------------------------------------------------
    def _on_export_pdf(self, *_):
        dlg = Gtk.FileDialog(initial_name=f"lineups-{self.cur_mode}.pdf")
        dlg.save(self, None, self._pdf_chosen)

    def _pdf_chosen(self, dlg, result):
        try:
            f = dlg.save_finish(result)
        except GLib.Error:
            return                                  # annulé
        path = f.get_path()
        lineups, gap, mode = list(self.lineups), self.opts.br_gap, self.cur_mode

        def work():
            try:
                br.render_pdf(lineups, path, gap=gap, mode=mode)
                GLib.idle_add(self._toast, self.t("t_pdf_ok", n=Path(path).name))
            except Exception as exc:
                GLib.idle_add(self._toast, self.t("t_pdf_ko", e=exc))

        threading.Thread(target=work, daemon=True).start()


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id="io.github.pixtolero.WtBrLineups", flags=Gio.ApplicationFlags.FLAGS_NONE)

    def do_activate(self):
        register_icon_paths()
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        win = self.props.active_window or MainWindow(self)
        win.present()


if __name__ == "__main__":
    sys.exit(App().run(sys.argv))
