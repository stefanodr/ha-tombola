"""Meanings of the 90 numbers (family friendly Italian)."""

_TEXT = """l'Italia|la bambina|il gatto|il maiale|la mano|quella che guarda per terra|il vaso
la Madonna|la figliolanza|i fagioli|i topolini|il soldato|Sant'Antonio|l'ubriaco|il ragazzo
il sedere|la disgrazia|il sangue|la risata|la festa|la donna nuda|il pazzo|lo scemo|le guardie
Natale|Sant'Anna|il vaso da notte|il seno|il padre dei bambini|le palle del tenente
il padrone di casa|il capitone|gli anni di Cristo|la testa|l'uccellino|le nacchere|il monaco
le botte|la corda al collo|l'ernia|il coltello|il caffè|la donna al balcone|il carcere
il vino buono|i soldi|il morto|il morto che parla|il pezzo di carne|il pane|il giardino
la mamma|il vecchio|il cappello|la musica|la caduta|il gobbo|il pacco|i peli|il lamento
il cacciatore|il morto ammazzato|la sposa|la marsina|il pianto|le due zitelle
il totano nella chitarra|la zuppa cotta|sottosopra|il palazzo|l'uomo da niente|la meraviglia
l'ospedale|la grotta|Pulcinella|la fontana|le gambe delle donne|la bella ragazza|il ladro
la bocca|i fiori|la tavola imbandita|il maltempo|la chiesa|le anime del purgatorio|il negozio
i pidocchi|i caciocavalli|la vecchia|la paura"""

SMORFIA: dict[int, str] = dict(
    enumerate((item for line in _TEXT.splitlines() for item in line.split("|")), 1)
)


def _numbered(text: str) -> dict[int, str]:
    return dict(
        enumerate((item for line in text.splitlines() for item in line.split("|")), 1)
    )


_FUN = """il primo brindisi|la coppia al veglione|il gatto sotto l'albero|il panettone senza canditi|la mancia della nonna|il parente in ritardo|il nano da giardino
il bis di lasagne|lo zio che russa|le pagelle|le gambe sotto il tavolo|la dozzina di struffoli|il tredicesimo a tavola|il messaggio all'ex|il quarto d'ora accademico
il primo motorino|il gatto nero in ferie|finalmente la patente|la dieta da lunedì|il regalo riciclato|la prima busta paga|le paperelle in fila|la fortuna sfacciata|il pandoro conteso|il cenone infinito
il mal di pancia|la ciabatta volante|il telecomando scomparso|il gnocco del giovedì|la trentina ruggente|la coda alle poste|il dentista sorridente|gli anni portati benissimo|il calzino spaiato|il parcheggio impossibile|il wifi che non va|la sveglia ignorata
il febbrone da uomo|la suocera in visita|gli anta suonati|il selfie venuto male|la risposta a tutto|la foto del piatto|il resto in caramelle|a metà dell'opera|il vigile in agguato|il morto che chiede il wifi|il lunedì mattina|il mezzo secolo di saggezza
il giardiniere distratto|la mamma che chiama per intero|l'ombrello dimenticato|il cappello ridicolo|il karaoke stonato|la scivolata di classe|il nonno che bara|il pacco in giacenza|la depilazione rimandata|la pensione miraggio
il portiere con le mani di burro|la sposa in scarpe da ginnastica|la marmotta in letargo|il pianto da cipolla|il bacio sotto il vischio|il diavoletto del frigo|il mandolino scordato|la zuppiera della nonna|il sottosopra in cameretta|il condominio in assemblea|la settantena in forma
l'amico scroccone|la meraviglia del discount|il medico su internet|la grotta del presepe|il tre quarti di secolo|la fontana che perde|le ginocchia scricchiolanti|la bella addormentata sul divano|il ladro di cioccolatini|la bocca piena che parla
i fiori del giorno dopo|la tavolata da guinness|il temporale sui panni stesi|il campanile alle sette|gli avanzi fino a Pasqua|la bottega dei miracoli|la zanzara di dicembre|il formaggio con le pere|la nonna sprint|la paura della bilancia"""

_ODD = """un unicorno in tangenziale|due pinguini al bancomat|un triceratopo timido|il divano a quattro ruote|la manina dell'alieno|una lumaca in ritardo|i sette nani in sciopero
un polpo che fa la calza|un gatto con la cravatta|dieci piccioni in riunione|due grissini innamorati|una mozzarella astronauta|il fantasma allergico|un cactus che abbraccia|un quarto di luna fritta
il frigorifero parlante|la suora sullo skateboard|un canguro postino|la zucca laureata|un drago col raffreddore|il pesce rosso ragioniere|due cigni in pedalò|il vampiro vegetariano|un'ape in pigiama|un quarto di secolo di calzini
la carriola volante|un riccio dal barbiere|una banana detective|il sindaco dei pesci|una balena in ascensore|il mago senza cappello|una forchetta ribelle|il bradipo centometrista|la testa tra le nuvole|un tostapane filosofo|una giraffa col torcicollo
il semaforo daltonico|la mucca sul tetto|il postino di Marte|un armadio che sbadiglia|il coccodrillo dal dentista|la nuvola a noleggio|un gufo che dorme di notte|due sedie che litigano|il carciofo ballerino|una pecora elettrica|il prosciutto pensieroso
la gondola in montagna|il cavaliere senza cavallo|una talpa con gli occhiali|il pane che risponde|la mamma dei calzini persi|il cetriolo volante|un'orchestra di rane|la lavatrice sonnambula|un elefante sul monopattino|il gelato al ragù
un cinghiale in smoking|la sirena di montagna|il pollo ventriloquo|una pantofola reale|il tricheco estetista|due calamari gemelli|la chitarra di spaghetti|una minestra in fuga|il mondo alla rovescia|il condominio su palafitte
un fungo col mutuo|la scimmia notaio|un fenicottero zoppo|la caverna col citofono|Pulcinella sul razzo|una fontana di aranciata|le galline in yoga|la principessa idraulica|un ladro di starnuti|una bocca che fischia da sola
un mazzo di broccoli|la tavola da surf imbandita|la tempesta in un bicchiere|una campana stonata|il purgatorio delle penne senza tappo|il negozio di niente|la pulce palestrata|un caciocavallo impiccione|la vecchietta motociclista|una renna in ferie|il pinguino freddoloso|un ombrello subacqueo|la paura delle polpette"""

DEFAULT_VERSION = "classica"
VERSIONS: dict[str, dict[int, str]] = {
    DEFAULT_VERSION: SMORFIA,
    "divertente": _numbered(_FUN),
    "assurda": _numbered(_ODD),
}
