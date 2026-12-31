"""Registry der Adapter. Neue Adapter werden hier eingetragen (P1)."""

from loipen.adapters.allgaeu_gemeinden import ALLGAEU_SEITEN
from loipen.adapters.allgaeu_vereine import ALLGAEU_VEREINE
from loipen.adapters.gemeindeseiten import GEMEINDESEITEN, MARTELL
from loipen.adapters.netzseiten import NETZSEITEN
from loipen.adapters.allgaeu_stadt import KemptenAdapter, LeutkirchAdapter
from loipen.adapters.allgaeu_orte import FuessenAdapter, IntermapsListeAdapter, KleinwalsertalAdapter, TraminoBoxAdapter
from loipen.adapters.westallgaeu import BregenzerwaldBerichtAdapter, OberreuteAdapter, ScheideggAdapter
from loipen.adapters.alb import SphaereAlbAdapter
from loipen.adapters.aschau import AschauAdapter
from loipen.adapters.chiemgau_web import ChiemgauWebAdapter
from loipen.adapters.ats import AtsAdapter
from loipen.adapters.base import Adapter
from loipen.adapters.eopoi import EoPoiAdapter
from loipen.adapters.handloipen import HandloipenAdapter
from loipen.adapters.hohtann import HohtannAdapter
from loipen.adapters.inntal import InntalAdapter
from loipen.adapters.hochschwarzwald import HochschwarzwaldListeAdapter
from loipen.adapters.intermaps import IntermapsAdapter
from loipen.adapters.intermaps_bericht import IntermapsBerichtAdapter
from loipen.adapters.feratel_liste import FeratelListeAdapter
from loipen.adapters.montafon import MontafonAdapter
from loipen.adapters.intermaps_srm import IntermapsSrmAdapter
from loipen.adapters.muensingen import MuensingenAdapter
from loipen.adapters.intermaps_schneebericht import IntermapsSchneeberichtAdapter
from loipen.adapters.kaernten import NlwBerichtAdapter
from loipen.adapters.kaunertal import KaunertalAdapter
from loipen.adapters.kitzalps import KitzAlpsAdapter
from loipen.adapters.langlaufdorf import LanglaufdorfAdapter
from loipen.adapters.nordschwarzwald import FreudenstadtLoipenAdapter, LoipenportalNordschwarzwaldAdapter
from loipen.adapters.notschrei import NotschreiAdapter
from loipen.adapters.loipenportal import LoipenportalAdapter
from loipen.adapters.oberland import AlpenweltKarwendelAdapter, LenggriesAdapter, ZweiSeenLandAdapter
from loipen.adapters.osttirol import OsttirolAdapter
from loipen.adapters.schweiz import MySwitzerlandAdapter
from loipen.adapters.reitimwinkl import ReitImWinklAdapter
from loipen.adapters.seefeld import SeefeldAdapter
from loipen.adapters.stammdaten import StammdatenAdapter
from loipen.adapters.steiermark import SteiermarkLoipenberichtAdapter
from loipen.adapters.sueddeutschland import SUEDDEUTSCHLAND_SEITEN
from loipen.adapters.suedtirol import DolomitiNordicSkiAdapter, OpenDataHubAdapter
from loipen.adapters.tirolat import TirolAtAdapter
from loipen.adapters.tourinfra import TourinfraAdapter
from loipen.adapters.tvb_tabelle import TvbTabelleAdapter
from loipen.adapters.oetztal import OetztalAdapter
from loipen.adapters.reo_cloud import ReoCloudAdapter
from loipen.adapters.paznaun import PaznaunAdapter
from loipen.adapters.pitztal import PitztalAdapter
from loipen.adapters.serfaus import SerfausAdapter
from loipen.adapters.tiroler_oberland import TirolerOberlandAdapter
from loipen.adapters.tourismus_mco import TourismusMcoAdapter
from loipen.adapters.tramino_wsb import TraminoWsbAdapter
from loipen.adapters.tvb_tirol import AchenseeAdapter, KaiserwinklAdapter, KufsteinToursAdapter, SkidataAdapter, StAntonAdapter
from loipen.adapters.oberoesterreich import OberoesterreichAdapter
from loipen.adapters.pfaffenwinkel import PfaffenwinkelAdapter
from loipen.adapters.salzburgerland_orte import LammertalAdapter, RaurisAdapter
from loipen.adapters.toelzerland import ToelzerlandAdapter
from loipen.adapters.vereinsseiten import VEREINSSEITEN
from loipen.adapters.waldsportpark import WaldsportparkAdapter
from loipen.adapters.wilderkaiser import WilderKaiserAdapter
from loipen.adapters.wintersport_arena import WintersportArenaAdapter

ADAPTERS: dict[str, Adapter] = {
    "ats": AtsAdapter(), "aschau": AschauAdapter(), "chiemgau_web": ChiemgauWebAdapter(),
    "tourinfra": TourinfraAdapter(), "tirolat": TirolAtAdapter(),
    "langlaufdorf": LanglaufdorfAdapter(), "stammdaten": StammdatenAdapter(), "handloipen": HandloipenAdapter(), "inntal": InntalAdapter(),
    "kitzalps": KitzAlpsAdapter(), "seefeld": SeefeldAdapter(), "reitimwinkl": ReitImWinklAdapter(),
    "achensee": AchenseeAdapter(), "skidata": SkidataAdapter(), "kufstein_tours": KufsteinToursAdapter(), "kaiserwinkl": KaiserwinklAdapter(),
    "stanton": StAntonAdapter(), "nlw": NlwBerichtAdapter(),
    "dolomiti": DolomitiNordicSkiAdapter(), "opendatahub": OpenDataHubAdapter(),
    "myswitzerland": MySwitzerlandAdapter(), "steiermark": SteiermarkLoipenberichtAdapter(),
    "tvb_tabelle": TvbTabelleAdapter(), "wilderkaiser": WilderKaiserAdapter(),
    # P31: Tiroler Ortsseiten zur Querpruefung (E-24)
    "oetztal": OetztalAdapter(), "pitztal": PitztalAdapter(), "tiroler_oberland": TirolerOberlandAdapter(),
    "serfaus": SerfausAdapter(), "paznaun": PaznaunAdapter(),
    # P32 (E-24): Ortsseiten Innsbruck, Hall-Wattens, Silberregion Karwendel
    "intermaps": IntermapsAdapter(), "tourismus_mco": TourismusMcoAdapter(),
    # P33: Osttirol, Zugspitz Arena (E-24)
    "osttirol": OsttirolAdapter(), "intermaps_schneebericht": IntermapsSchneeberichtAdapter(),
    # P59 (17.12.2026): Intermaps-Bericht im Layout basic_report (Berchtesgaden), nur Test
    "intermaps_bericht": IntermapsBerichtAdapter(),
    # P61 (17.12.2026): Statusliste einer Ortsseite mit feratel-Shortcode (Oberwiesenthal), nur Test
    "feratel_liste": FeratelListeAdapter(),
    # P64/P65 (23.12.2026): Wintersport-Arena Sauerland und LLG Hohtann-Belchen, nur Test
    "wintersport_arena": WintersportArenaAdapter(), "hohtann": HohtannAdapter(),
    # P104 (25.12.2026): Nordic-Center Notschrei, nur Test
    "notschrei": NotschreiAdapter(),
    # P62 (17.12.2026): Oeffnungsstatus von montafon.at, nur Test
    "montafon": MontafonAdapter(),
    # P63 (17.12.2026): Intermaps-Schneebericht Damuels-Mellau, nur Test (P17-Ausnahme)
    "intermaps_srm": IntermapsSrmAdapter(),
    # P38: Allgaeu ueber Gemeinde- und Tourismusseiten (nur Test)
    "tramino_wsb": TraminoWsbAdapter(), "tramino_box": TraminoBoxAdapter(), "eopoi": EoPoiAdapter(),
    "kleinwalsertal": KleinwalsertalAdapter(), "fuessen": FuessenAdapter(), "intermaps_liste": IntermapsListeAdapter(),
    # Allgaeu-Nachtrag 30.11.2026: Staedte Kempten und Leutkirch (nur Test)
    "kempten": KemptenAdapter(), "leutkirch": LeutkirchAdapter(),
    "scheidegg": ScheideggAdapter(), "bregenzerwald_bericht": BregenzerwaldBerichtAdapter(), "oberreute": OberreuteAdapter(),
    # P45: Oberland (Alpenwelt Karwendel, Kochel/Walchensee), nur Test
    "alpenwelt_karwendel": AlpenweltKarwendelAdapter(), "zwei_seen_land": ZweiSeenLandAdapter(), "lenggries": LenggriesAdapter(),
    # P49/P50: Nordschwarzwald und Schwaebische Alb (nur Test)
    "alb_sphaere": SphaereAlbAdapter(), "muensingen": MuensingenAdapter(), "hochschwarzwald": HochschwarzwaldListeAdapter(),
    "freudenstadt": FreudenstadtLoipenAdapter(), "loipenportal_nordschwarzwald": LoipenportalNordschwarzwaldAdapter(),
    # P52: REO-Cloud Landkreis Miesbach (GraphQL per POST), nur Test
    "reo_cloud": ReoCloudAdapter(),
    # P48: Loipenportal (SIS/DSV), nur Test
    "loipenportal": LoipenportalAdapter(),
    # 11.12.2026: Kaunertal, Loipenliste und Detailseiten von kaunertal.com (nur Test)
    "kaunertal": KaunertalAdapter(),
    # 13.12.2026: Waldsportpark Ebersberg (Moder-Plan), nur Test
    "waldsportpark": WaldsportparkAdapter(),
    # 13.12.2026: Pfaffenwinkel (Moder-Plan Oberland), nur Test
    "pfaffenwinkel": PfaffenwinkelAdapter(),
    # 19.12.2026: Tölzer Land Tourismus (Jachental-Loipe), nur Test
    "toelzerland": ToelzerlandAdapter(),
    # P81/P82/P84 (24.12.2026): Lammertal und Rauris, Loipengebiete in Oberoesterreich, nur Test
    "lammertal": LammertalAdapter(), "rauris": RaurisAdapter(), "oberoesterreich": OberoesterreichAdapter(),
    # P86-P90 (24.12.2026): Gemeinde- und Vereinsseiten mit Loipenbericht, nur Test
    **GEMEINDESEITEN,
    # Martell (27.12.2026): Biathlonzentrum Grogg, nur Test
    **MARTELL,
    # P95-P97 (25.12.2026): Vereins- und Gemeindeseiten im Allgaeu
    **ALLGAEU_SEITEN,
    # P109 (31.12.2026): Vereins- und Liftseiten im Allgaeu
    **ALLGAEU_VEREINE,
    # P100-P102 (25.12.2026): weisse Flecken in Bayern und Baden-Wuerttemberg, nur Test
    **SUEDDEUTSCHLAND_SEITEN,
    **NETZSEITEN,
    # P107, P108, P110 (31.12.2026): Vereins- und Gemeindeseiten ausserhalb des Allgaeus
    **VEREINSSEITEN,
}
