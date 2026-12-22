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
