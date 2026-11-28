"""Lexical markers of AI text: HARD BANS and the quick scanner (Italian).

The wordlists are extracted one-to-one from SKILL.md (the "Ban assoluti" and
"Scanner rapido: parole-marcatore dell'IA" sections). This is the deterministic,
greppable half of Audit mode: what does not require an LLM. Semantics (calques,
irony, translationese) are deliberately NOT caught here: that needs the skill
itself.

Source of truth = SKILL.md. When you update bans/markers, edit both files.

Calibration grounded in CORPUS-MARKERS-IT (25.06.2026): the ✅ core is measured
on Italian sources; the candidate layer (English calques still to be validated
with a native speaker) lives in the scanner, not in the hard bans — so a single
plausible calque does not fail the text.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# --- HARD BANS -----------------------------------------------------------
# Absolute-ban constructs. Each item is (name, regex). Regexes are
# case-insensitive, applied to inflected forms where safe.
#
# Inclusion criterion: only multi-word constructs with high specificity and a
# low false-positive rate, ✅ measured on Italian sources (see
# CORPUS-MARKERS-IT §1 "Nucleo" and §4). Single connectives (inoltre, tuttavia…)
# are NOT bans: they are normal Italian words, the signal is DENSITY —
# they live in the scanner.
HARD_BANS: list[tuple[str, str]] = [
    # Negative parallelism — the strongest GPT signature (Pangram + Esposito:
    # 3-4 per 300 words = "AI radar"). Calque of "not only… but also".
    ("Non solo X, ma anche Y", r"\bnon\s+solo\b[^.!?]{1,60}?\b(ma|bensì)\s+anche\b"),
    ("Non si tratta (solo) di X, ma di Y",
     r"\bnon\s+si\s+tratta\b[^.!?]{1,60}?\b(ma|bensì)\b"),
    # Requires the comma: rhetorical parallelism uses it ("Non è un costo, è
    # un investimento"). Without the comma we avoid false positives on plain
    # coordination clauses ("non è qui ma è arrivato").
    ("Non è X, (ma) è Y", r"\bnon\s+è\b[^.!?]{1,40},\s*(ma\s+)?è\b"),
    # "gioca/svolge un ruolo cruciale/fondamentale/chiave" — calque of
    # "plays a crucial role".
    ("Gioca/svolge un ruolo cruciale/fondamentale/chiave",
     r"\b(gioc|svolg)\w+\s+un\s+ruolo\s+(cruciale|fondamentale|chiave|centrale|importante|decisivo)\b"),
    # Formulaic conclusions — top marker, only at the start of a sentence/clause.
    ("In conclusione / In sintesi / In definitiva / Per concludere / Riassumendo",
     r"(?:^|[.!?…:;]\s+)\s*(in\s+conclusione|in\s+sintesi|in\s+definitiva|per\s+concludere|riassumendo|tirando\s+le\s+somme)\b"),
    # Metatextual "empty transitions", documented (navigaweb).
    ("È importante notare/sottolineare che",
     r"\bè\s+importante\s+(notare|sottolineare|ricordare|evidenziare)\s+che\b"),
    ("Va notato/detto/sottolineato che",
     r"\bva\s+(notato|detto|sottolineato|ricordato|evidenziato)\s+che\b"),
    ("È interessante notare che", r"\bè\s+interessante\s+notare\s+che\b"),
    ("Vale la pena ricordare/sottolineare/notare",
     r"\bvale\s+la\s+pena\s+(di\s+)?(ricordare|sottolineare|notare|evidenziare|menzionare)\b"),
    # Em-dash: rare in native Italian, therefore suspicious —
    # a STRONGER marker than in English (navigaweb, geopop, aranzulla).
    ("Trattino lungo (em-dash «—»)", r"—"),
    # Calque of "harness/unlock the (full) potential".
    ("Sfruttare/sbloccare il (pieno) potenziale",
     r"\b(sfrutta\w+|sblocca\w+|liberare?)\s+(il\s+|tutto\s+il\s+)?(pieno\s+)?potenziale\b"),
    # Empty opening #1 (calque of "in today's world / in the digital age").
    ("Nel mondo di oggi / Nell'era digitale / Al giorno d'oggi",
     r"\b(nel\s+mondo\s+di\s+oggi|nell['’]era\s+digitale|al\s+giorno\s+d['’]oggi|ai\s+giorni\s+nostri)\b"),
    # Empty-opening variant: "in un mondo/contesto/scenario sempre più …".
    ("In un mondo/contesto/scenario sempre più …",
     r"\bin\s+un\s+(mondo|contesto|scenario|panorama|mercato)\s+sempre\s+più\b"),
    # Motivational cliché (calque of "take it to the next level").
    ("Portare al livello successivo / al prossimo livello",
     r"\b(portare|porta|portano|spingere|spinge)\s+[^.!?]{0,30}?\bal\s+(livello\s+successivo|prossimo\s+livello)\b"),
    # Marketing stamp with zero informative value (calque of "open new horizons").
    ("Aprire nuovi orizzonti / scenari / prospettive",
     r"\b(apr\w+|spalanca\w+|dischiud\w+)\s+(nuov\w+\s+)?(orizzont\w+|scenari\w*|prospettiv\w+|possibilità)\b"),
]

# --- Quick scanner: marker-word categories -------------------------------
# Values = phrases for substring search (case-insensitive). Some are
# stems, to catch inflected forms. An entry prefixed with "re:" is
# treated as a regex; the others as a literal substring.
SCANNER: dict[str, list[str]] = {
    # Connective overload: normal Italian words, the signal is
    # DENSITY + positional regularity (fastweb, navigaweb, aranzulla).
    "Connectives": [
        "inoltre", "tuttavia", "pertanto", "di conseguenza", "dunque",
        "quindi", "infatti", "ciononostante", "nondimeno",
    ],
    # Structural calques / translationese (Treccani "IA-taliano"; De Cesare
    # "impronte algoritmiche dell'inglese").
    "Calques/Translationese": [
        "basato su", "basati su", "in termini di", "a livello di",
        "quando si tratta di", "d'altra parte", "dall'altra parte",
        "in tal senso", "in questo senso", "al fine di",
    ],
    # Inflation / overused adjectives (hwupgrade, fastweb, Pangram).
    "Inflation": [
        "cruciale", "fondamentale", "rivoluzionari", "innovativ",
        "all'avanguardia", "senza precedenti", "di vitale importanza",
        "di fondamentale importanza", "straordinari", "imprescindibil",
    ],
    # Empty openings (calques of "in today's world"). Candidate layer ⚠️.
    "Empty-openings": [
        "nel mondo di oggi", "nell'era digitale", "al giorno d'oggi",
        "nel panorama attuale", "nel panorama", "nello scenario",
        "non è un segreto che", "nell'odierno", "ai giorni nostri",
    ],
    # Chatbot artifacts — candidate layer (English calques, §2.D).
    "Chatbot": [
        "ottima domanda", "certamente!", "spero che questo ti sia utile",
        "spero ti sia utile", "sono qui per aiutarti",
        "fammi sapere se hai bisogno", "come modello di intelligenza artificiale",
        "in qualità di ia", "in quanto ia", "non esitare a chiedere",
        "con piacere!",
    ],
    # Motivational calques (esplorare/delve, harness, navigate, journey —
    # top in Pangram, navigaweb, Max Planck).
    "Motivational-calques": [
        "esplorare", "approfondire", "addentrarsi", "navigare nel",
        "navigare attraverso", "un viaggio alla scoperta",
        "portare al livello successivo", "al prossimo livello",
        "spingersi oltre", "abbracciare il", "intraprendere un viaggio",
    ],
    # Conclusion formulas (also mid-text → listed here for density).
    "Conclusion-formulas": [
        "in conclusione", "in sintesi", "in definitiva", "per concludere",
        "riassumendo", "in breve", "tirando le somme", "per riassumere",
    ],
    # Contextualizers.
    "Contextualizers": [
        "in un contesto", "alla luce di", "sullo sfondo di",
        "tenendo conto", "considerando", "tenuto conto", "alla luce delle",
    ],
    # Marketing solutions (hwupgrade).
    "Marketing-solutions": [
        "soluzione completa", "soluzione efficace", "soluzione su misura",
        "soluzione chiavi in mano", "approccio olistico",
        "approccio su misura", "soluzioni innovative", "valore aggiunto",
    ],
    # False friends / semantic calques (it.wikipedia, Terminologia etc.) +
    # tecno-anglicismi. A semantic calque: the wrong sense borrowed from English.
    "False-friends": [
        "eventualmente", "attualmente", "implementare", "performante",
        "supportare", "processare", "omittare", "evidenze", "asset",
        "deliverable", "committment", "schedulare", "triggerare",
    ],
    # Modal hedges.
    "Modal-hedges": [
        "può rappresentare", "può contribuire", "potrebbe essere utile",
        "è in grado di", "mira a", "si propone di", "permette di",
        "consente di ottenere",
    ],
    # Gerund calques (superficial -ing analyses: "evidenziando come…").
    "Gerund-calques": [
        "evidenziando come", "sottolineando l'importanza", "dimostrando che",
        "permettendo di", "garantendo che", "offrendo un", "rendendolo",
    ],
    # Parallelisms (substrings to measure DENSITY of the construct;
    # the hard bans above catch the full form).
    "Parallelisms": ["non solo", "non si tratta", "non è tanto"],
    # Authoritative truisms.
    "Truisms": [
        "è importante ricordare che", "alla fine dei conti", "in fin dei conti",
        "per sua natura", "a tutti gli effetti", "in ultima analisi",
    ],
    # Emoji decor.
    "Emoji-decor": ["⚡", "✨", "🎯", "🔥", "💡", "🚀"],
    # Technical traces of copy-paste from the chatbot UI. Unambiguous:
    # they never occur in human text. LINGUISTICALLY NEUTRAL — kept
    # verbatim. Prefix "re:" = regex, anything else = substring.
    "Copy-paste-artifacts": [
        ":contentReference", "oai_citation", "utm_source=chatgpt.com",
        "utm_source=openai", "grok_card://", "attached_file://",
        "vertexaisearch.cloud.google.com/grounding-api-redirect",
        "](sandbox:/mnt/data/", "attributableIndex",
        r"re:oaicite:\d+",
        r"re:turn\d+(?:search|fetch|file)\d+",          # turnNsearchN and similar
        r"re:citeturn\d+[a-z]+\d+",                     # joined citation label
        r"re:【\d+(?::\d+)?†source】",                    # OpenAI Assistants
        r"re:\[citation:\d+\]",                         # Perplexity style
        r"re:[\ue200-\ue204]",                       # invisible ChatGPT citation separators
        r"re:</?think>",                                # reasoning leftovers (DeepSeek etc.)
    ],
}

# Deverbal nominalization suffixes (nominal style / burocratese) that the
# skill orders to reopen into verbs. Measured in morphology.py.
NOMINALIZATION_SUFFIXES = ("zione", "zioni", "mento", "menti", "ità", "aggio", "anza", "enza")


@dataclass
class MarkerHit:
    category: str
    marker: str
    count: int
    positions: list[int] = field(default_factory=list)


def _find_all(text: str, needle_regex: str) -> list[int]:
    return [m.start() for m in re.finditer(needle_regex, text, re.IGNORECASE)]


def scan_hard_bans(text: str) -> list[MarkerHit]:
    """Find HARD BANS constructs. Any occurrence = failure."""
    hits: list[MarkerHit] = []
    for name, pat in HARD_BANS:
        pos = _find_all(text, pat)
        if pos:
            hits.append(MarkerHit("HARD BAN", name, len(pos), pos))
    return hits


def scan_markers(text: str) -> list[MarkerHit]:
    """Run the quick-scanner categories. Returns only the occurrences.

    An entry prefixed with "re:" is treated as a regular expression,
    the others as a literal substring (case-insensitive).
    """
    hits: list[MarkerHit] = []
    for cat, phrases in SCANNER.items():
        for phrase in phrases:
            pat = phrase[3:] if phrase.startswith("re:") else re.escape(phrase)
            pos = _find_all(text, pat)
            if pos:
                hits.append(MarkerHit(cat, phrase.removeprefix("re:"), len(pos), pos))
    return hits


def marker_verdict(marker_hits: list[MarkerHit]) -> str:
    """Scale from SKILL.md: 0-2 clean, 3-5 suspicious, 6+ AI.
    A copy-paste artifact = unambiguous evidence: immediate verdict, off-scale."""
    if any(h.category == "Copy-paste-artifacts" for h in marker_hits):
        return "copy-paste artifacts from a chatbot: text pasted from an AI response"
    total = sum(h.count for h in marker_hits)
    if total <= 2:
        return f"{total} — probably clean text"
    if total <= 5:
        return f"{total} — suspicious"
    return f"{total} — AI generation highly likely"
