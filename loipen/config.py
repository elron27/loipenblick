"""Einstellungen aus Umgebungsvariablen bzw. .env (B4). Secrets stehen nie im Repository."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="LOIPEN_", extra="ignore")

    database_url: str = "postgresql+psycopg://loipen:loipen@db:5432/loipen"
    config_dir: str = "config"
    # Ausgabe des Generators; der Container "vorschau" liefert genau diesen Ordner aus (B12)
    site_dir: str = "site"
    backup_dir: str = "backup"
    timezone: str = "Europe/Berlin"
    user_agent: str = "LoipenBot/0.1 (privat; Kontakt: siehe .env)"
    request_delay_s: float = 5.0
    # Ein Zustand aelter als stale_days gilt als unbekannt
    stale_days: int = 7
    ntfy_url: str | None = None
    # Oeffentlicher Push ohne Konto (N10): ntfy-Themen je Loipe und Gebiet. Leer = aus, die Seite zeigt nichts.
    # Das Praefix steht auf der Seite (3 bis 40 Zeichen, Buchstaben, Ziffern, - und _).
    push_praefix: str | None = None
    push_server: str = "https://ntfy.sh"
    push_token: str | None = None  # nur mit ntfy-Konto (Themen reservieren, hoehere Grenze)
    push_max_tag: int = 150  # ntfy.sh ohne Konto erlaubt 250 Nachrichten am Tag, der Rest bleibt fuer ntfy_url
    # Livegang (docs/livegang.md). Alles leer = nur lokale Vorschau, kein Upload.
    # B8/B21: Ziel des Uploads, z. B. sftp://benutzer@host:22/pfad oder ftps://benutzer@host/pfad
    upload_url: str | None = None
    upload_passwort: str | None = None
    upload_schluessel: str | None = None  # Pfad zum privaten SSH-Schluessel (statt Passwort)
    upload_known_hosts: str = "/app/geheim/known_hosts"  # Fingerabdruck des Servers (Pflicht bei SFTP)
    oeffentliche_url: str | None = None  # https://<domain>, zum Pruefen nach dem Upload
    upload_wartezeiten_s: str = "30,120,600"  # Pausen zwischen den drei Versuchen
    heartbeat_url: str | None = None  # B22, z. B. https://hc-ping.com/<uuid>
    oeffentlich: bool = False  # True erst nach Stefans Freigabe: Suchmaschinen erlaubt
    # B35: Live-Seite mit vermindertem Datensatz (docs/vorschau.md). Nur Quellen mit erlaubnis liegt_vor.
    # vorschau=true baut sie zusaetzlich in vorschau_site_dir; mit vorschau_upload_url wird sie auch hochgeladen,
    # aber nur mit vollstaendigem Impressum, Hoster (Datenschutz) und einer https-Adresse in vorschau_url.
    vorschau: bool = False
    vorschau_site_dir: str = "site-vorschau"
    vorschau_upload_url: str | None = None  # eigenes FTP-/SFTP-Konto fuer den Web-Ordner der Hauptadresse
    vorschau_upload_passwort: str | None = None
    vorschau_url: str | None = None  # z. B. https://loipen-blick.de, zum Pruefen nach dem Upload
    vorschau_suchmaschinen: bool = False  # True = Suchmaschinen erlaubt, Sitemap und IndexNow (nur auf Stefans Wort)
    vorschau_hinweis: bool = False  # True = Band "Vorschau, nicht immer aktuell" oben auf jeder Seite
    # B6: Impressum und Datenschutz. Anschrift mit "|" fuer Zeilenumbrueche.
    impressum_name: str | None = None
    impressum_anschrift: str | None = None
    impressum_email: str | None = None
    hoster: str | None = None  # Name und Anschrift des Webhosters fuer die Datenschutzerklaerung
    log_tage: int = 7
    datenschutz_datei: str | None = None  # eigener Text (HTML-Ausschnitt) statt der Vorlage
    # U46/E-28: Spendenlink (z. B. https://paypal.me/name oder https://buymeacoffee.com/name). Leer = kein Link.
    spenden_url: str | None = None
    # E-Mail-Abo und Fehlermeldungen (E-18). Aktiv, wenn oeffentliche_url, abo_schluessel und abo_absender
    # gesetzt sind. Der Schluessel steht nur hier; auf dem Webspace liegt sein SHA-256.
    abo_schluessel: str | None = None
    abo_absender: str | None = None  # z. B. abo@loipenblick.de, Postfach beim Webhoster
    abo_meldungen_an: str | None = None  # Meldungen falscher Angaben (N9); leer = impressum_email
    abo_datenordner: str = ""  # leer = abo/daten auf dem Webspace; besser ausserhalb des Web-Ordners
    # E-46: Langlaeufer-Meldungen zum Loipenzustand (M1-M10), braucht das Abo oben. Standard aus (M9 AK 1).
    # Auf der oeffentlichen Seite (oeffentlich=True) nur zusaetzlich mit meldungen_oeffentlich (M9 AK 3).
    meldungen_aktiv: bool = False
    meldungen_oeffentlich: bool = False
    meldungen_vorab_freigabe: bool = False  # True = erst nach Freigabe im Push sichtbar (M9 AK 2)
    meldungen_stunden: int = 72  # so lange sichtbar, danach am Webspace geloescht (M7)
    seitenname: str = "Loipenblick"
    # B13/E-42: Besucherzaehler ohne Cookies (PHP im Ordner zaehler/). Leer = aus. Mindestens 12 Zeichen.
    # Auf dem Webspace liegt nur ein PBKDF2-Wert; das Passwort oeffnet zaehler/auswertung.php.
    zaehler_passwort: str | None = None
    zaehler_datenordner: str = ""  # leer = zaehler/daten im Web-Ordner (gesperrt)
    # E-47: versteckte Mitmach-Seite <Seite>/mithilfe/ (nur Testseite). Leer = aus. Mindestens 12 Zeichen.
    mithilfe_passwort: str | None = None
    mithilfe_datenordner: str = ""  # leer = mithilfe/daten im Web-Ordner (gesperrt)
    smtp_host: str | None = None
    smtp_port: int = 465
    smtp_benutzer: str | None = None
    smtp_passwort: str | None = None
    smtp_starttls: bool = False
    # Quellen-Waechter (B26): Mail an diese Adresse, wenn eine Quelle kaputt wirkt. Leer = impressum_email.
    # Absender ist abo_absender (oder diese Adresse selbst), Versand ueber den SMTP-Zugang oben.
    waechter_mail: str | None = None
    # B34: Worker-Log als Datei (rotierend) und Mail bei Absturz oder Fehlern. Leer = logs im Sicherungsordner.
    log_dir: str | None = None
    fehler_mail: str | None = None  # Empfaenger; leer = waechter_mail, sonst impressum_email
    fehler_mail_stunden: float = 6  # Fehler-Mails hoechstens so oft; 0 = nur bei Absturz
    # Stand des Images (Dockerfile, Workflow Image): Commit oder Tag. Zeigt nach einem Update, ob es angekommen ist.
    version: str = "selbst-gebaut"
    # Nur Testbetrieb (tests/stack): alle Abrufe an diesen Server statt ins Netz, siehe fetcher.py
    umleitung: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
