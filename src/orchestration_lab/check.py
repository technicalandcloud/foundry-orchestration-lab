"""End-to-end check: ``python -m orchestration_lab --check --provider all``.

Runs every pattern against every configured provider and checks the
*orchestration*, not the wording: who spoke, whether the stop criterion fired,
whether the right specialist got the handoff, whether tools were called.

- ✅ pass: the orchestration behaved as designed;
- ⚠️ warning: it worked, but a real model took a different path (e.g. skipped a tool);
- ❌ fail: an error, no result, or the orchestration did not do its job.

Providers that are not configured (no Gemini key, no ``azd up`` yet…) are skipped,
with the reason. The exit code is 1 if anything failed, so it can run in CI.
"""

from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass, field

from rich.table import Table

from .config import PROVIDERS, Provider, get_provider, load_env
from .display import Display, console
from .i18n import set_language, t, tr
from .patterns import PATTERNS, p3_group_chat
from .runner import run_pattern

PASS, WARN, FAIL, SKIP = "✅", "⚠️", "❌", "⏭️"

# Very common words, to check that the answer came back in the requested language.
_STOPWORDS = {
    "fr": {"le", "la", "les", "de", "des", "du", "et", "est", "une", "un", "pour", "avec", "vous", "à"},
    "en": {"the", "and", "is", "to", "of", "for", "with", "you", "a", "in", "on", "your"},
}


@dataclass
class Result:
    provider: str
    lang: str
    pattern: str
    status: str = PASS
    seconds: float = 0.0
    notes: list[str] = field(default_factory=list)
    crashed: bool = False  # the run raised: usually a connection or configuration problem

    def fail(self, note: str) -> None:
        self.status = FAIL
        self.notes.append(note)

    def warn(self, note: str) -> None:
        if self.status == PASS:
            self.status = WARN
        self.notes.append(note)


# ---------------------------------------------------------------- providers


def provider_ready(name: str) -> str | None:
    """None if the provider can be used, otherwise the reason it is skipped."""
    load_env()
    if name == "demo":
        return None
    if name == "gemini":
        if not os.getenv("GOOGLE_API_KEY"):
            return tr(
                "GOOGLE_API_KEY absent du .env (clé gratuite sur aistudio.google.com/apikey)",
                "GOOGLE_API_KEY missing from .env (free key at aistudio.google.com/apikey)",
            )
        return None
    if name == "foundry":
        if not os.getenv("FOUNDRY_PROJECT_ENDPOINT"):
            return tr(
                "FOUNDRY_PROJECT_ENDPOINT absent (lancez « azd up »)", "FOUNDRY_PROJECT_ENDPOINT missing (run 'azd up')"
            )
        return None
    return f"unknown provider {name}"


# ---------------------------------------------------------------- errors


def explain_error(provider: str, message: str) -> str:
    """Turns a raw client error into a short diagnosis with what to do."""
    m = message.lower()
    gemini_hints = [
        (
            ("api key not valid", "api_key_invalid", "invalid api key"),
            tr(
                "clé Gemini refusée : vérifiez GOOGLE_API_KEY dans le .env (aistudio.google.com/apikey)",
                "Gemini key rejected: check GOOGLE_API_KEY in .env (aistudio.google.com/apikey)",
            ),
        ),
        (
            ("503", "unavailable", "high demand", "overloaded"),
            tr(
                "503 : modèle Gemini saturé chez Google. Réessayez plus tard, ou changez "
                "GOOGLE_MODEL (par exemple gemini-3.1-flash-lite)",
                "503: Gemini model overloaded at Google. Try again later, or change "
                "GOOGLE_MODEL (e.g. gemini-3.1-flash-lite)",
            ),
        ),
        (
            ("429", "resource_exhausted", "quota"),
            tr(
                "quota gratuit Gemini atteint : patientez une minute (ou jusqu'au lendemain), "
                "testez une langue à la fois (--lang fr), ou essayez GOOGLE_MODEL=gemini-3.1-flash-lite",
                "Gemini free quota reached: wait a minute (or until tomorrow), test one language "
                "at a time (--lang en), or try GOOGLE_MODEL=gemini-3.1-flash-lite",
            ),
        ),
    ]
    hints = (gemini_hints if provider == "gemini" else []) + [
        (
            ("401", "unauthorized", "invalid token", "bad credentials"),
            tr(
                "401 : authentification refusée. Relancez « az login » (bon compte, bon tenant)",
                "401: authentication rejected. Run 'az login' again (right account, right tenant)",
            ),
        ),
        (
            ("403", "forbidden", "permissiondenied", "permission_denied"),
            tr(
                "403 : accès refusé. Vérifiez votre clé GOOGLE_API_KEY, ou un proxy qui bloque Google",
                "403: access denied. Check your GOOGLE_API_KEY, or a proxy blocking Google",
            )
            if provider == "gemini"
            else tr(
                "403 : accès refusé. Vérifiez vos droits (rôle Azure AI User sur Foundry)",
                "403: access denied. Check your permissions (Azure AI User role on Foundry)",
            ),
        ),
        (
            ("429", "rate limit", "ratelimit", "too many requests"),
            tr(
                "429 : quota atteint. Patientez quelques minutes, puis relancez",
                "429: quota reached. Wait a few minutes, then run again",
            ),
        ),
        (
            ("404", "unknown_model", "model not found", "deploymentnotfound", "not found"),
            tr(
                "404 : modèle introuvable. Vérifiez GOOGLE_MODEL / FOUNDRY_MODEL dans le .env",
                "404: model not found. Check GOOGLE_MODEL / FOUNDRY_MODEL in .env",
            ),
        ),
        (
            ("does not support tools", "tool", "function calling"),
            tr(
                "ce modèle ne gère pas l'appel d'outils : choisissez-en un autre",
                "this model does not support tool calling: pick another one",
            ),
        ),
        (
            (
                "connection error",
                "connecterror",
                "connection refused",
                "timed out",
                "timeout",
                "name resolution",
                "getaddrinfo",
            ),
            tr(
                "connexion impossible : vérifiez internet, un proxy, ou que le service tourne",
                "cannot connect: check your internet access, a proxy, or that the service is running",
            ),
        ),
        (
            ("azureclicredential", "az login", "credential"),
            tr("pas de session Azure : lancez « az login »", "no Azure session: run 'az login'"),
        ),
    ]
    for keys, hint in hints:
        if any(k in m for k in keys):
            return hint
    # Google and OpenAI errors embed a JSON body: its "message" is the useful part.
    found = re.findall(r'\\*"message\\*":\s*\\*"(.+?)\\*"', message)
    if found:
        return found[-1].replace("\\n", " ")[:300]
    last = message.strip().splitlines()[-1] if message.strip() else message
    return last[:300]


# ---------------------------------------------------------------- checks


def _language_ok(text: str, lang: str) -> bool:
    words = re.findall(r"[a-zàâçéèêëîïôûùüÿœ]+", text.lower())
    own = sum(w in _STOPWORDS[lang] for w in words)
    other = sum(w in _STOPWORDS["en" if lang == "fr" else "fr"] for w in words)
    return own >= other


def check_run(key: str, d: Display, errors: list[str], r: Result) -> None:
    """The orchestration checks for one pattern run."""
    if errors:
        r.fail(explain_error(r.provider, errors[0]))
        return
    if not d.final_result:
        r.fail(tr("aucun résultat final", "no final result"))
        return

    agents = set(d.speakers)
    if key == "sequential":
        expected = ["hr_analyst", "writer", "compliance_reviewer"]
        if [a for a in dict.fromkeys(d.speakers)] != expected:
            r.fail(tr(f"ordre inattendu : {d.speakers}", f"unexpected order: {d.speakers}"))
        if not {"get_employee_record", "get_policy"} <= set(d.tools_called):
            r.warn(tr("l'analyste n'a pas appelé ses deux outils", "the analyst did not call both tools"))

    elif key == "concurrent":
        missing = {"legal_advisor", "team_manager", "wellbeing_advisor"} - agents
        if missing:
            r.fail(tr(f"experts muets : {sorted(missing)}", f"silent experts: {sorted(missing)}"))

    elif key == "group-chat":
        reviews = [x for x in d.turns if x[0] == "inclusion_reviewer"]
        last_review = "".join(reviews[-1][1]).strip().upper() if reviews else ""
        rounds = len([a for a in d.speakers if a in ("job_ad_writer", "inclusion_reviewer")])
        if not last_review.startswith(p3_group_chat.APPROVAL_WORDS):
            r.fail(
                tr(
                    f"arrêt sans approbation après {rounds} tours (limite atteinte)",
                    f"stopped without approval after {rounds} rounds (limit reached)",
                )
            )
        elif rounds > p3_group_chat.MAX_ROUNDS:
            r.fail(tr(f"{rounds} tours, plus que la limite", f"{rounds} rounds, more than the limit"))
        else:
            r.notes.append(tr(f"approuvé en {rounds} tours", f"approved in {rounds} rounds"))

    elif key == "handoff":
        if not d.handoffs:
            r.fail(tr("aucun transfert : l'accueil a répondu lui-même", "no handoff: the front desk answered itself"))
        elif d.handoffs[0] != ("reception", "leave"):
            r.fail(tr(f"mauvais routage : {d.handoffs[0]}", f"wrong routing: {d.handoffs[0]}"))
        elif "submit_leave_request" not in d.tools_called:
            r.warn(tr("transfert correct, mais demande non enregistrée", "right handoff, but no request submitted"))
        else:
            r.notes.append(tr("transféré à leave, demande enregistrée", "handed off to leave, request submitted"))

    elif key == "magentic":
        workers = agents & {"hr_analyst", "it_manager", "writer"}
        if d.final_result.startswith("Workflow terminated due to reaching maximum"):
            r.fail(
                tr(
                    "limite de tours atteinte : le manager n'a jamais jugé la tâche terminée",
                    "round limit reached: the manager never considered the task done",
                )
            )
            return
        if not workers:
            r.fail(tr("le manager n'a délégué à personne", "the manager delegated to nobody"))
        elif len(workers) < 3:
            r.warn(tr(f"délégué à {len(workers)} agent(s) sur 3", f"delegated to {len(workers)} of 3 agents"))
        else:
            r.notes.append(tr("délégué aux 3 agents", "delegated to all 3 agents"))

    if r.status != FAIL and not _language_ok(d.final_result, r.lang):
        r.warn(tr("la réponse ne semble pas être en français", "the answer does not look like English"))


async def check_one(p: Provider, key: str, lang: str) -> Result:
    set_language(lang)
    r = Result(p.name, lang, key)
    errors: list[str] = []

    def listener(ev: dict) -> None:
        if ev["type"] == "error":
            errors.append(ev["message"])

    start = time.perf_counter()
    try:
        d = await run_pattern(PATTERNS[key], p, verbose=False, listener=listener)
        check_run(key, d, errors, r)
    except (Exception, SystemExit) as e:  # noqa: BLE001 — a check must report, not crash
        r.fail(explain_error(p.name, f"{type(e).__name__}: {e}"))
        r.crashed = True
    r.seconds = time.perf_counter() - start
    return r


async def run_checks(provider: str | None, patterns: list[str], languages: list[str]) -> int:
    """Runs the checks, prints the report and returns the exit code."""
    names = list(PROVIDERS) if provider == "all" else [get_provider(provider).name]
    results: list[Result] = []
    skipped: list[tuple[str, str]] = []

    for name in names:
        reason = provider_ready(name)
        if reason:
            skipped.append((name, reason))
            console.print(f"{SKIP}  [bold]{name}[/bold] : {reason}")
            continue
        broken = False
        for lang in languages:
            for key in patterns:
                if broken:
                    continue
                console.print(f"[dim]… {name} · {lang} · {key}[/dim]")
                # A fresh provider per run: no state carried over between patterns.
                results.append(await check_one(Provider(name), key, lang))
                last = results[-1]
                console.print(f"{last.status}  {name} · {lang} · {key}  [dim]({last.seconds:.1f} s)[/dim]")
                if last.crashed:
                    # Same cause, same result: no need to run the other patterns.
                    broken = True
                    skipped.append(
                        (
                            name,
                            tr(
                                "tests suivants ignorés : corrigez l'erreur ci-dessus",
                                "remaining checks skipped: fix the error above",
                            ),
                        )
                    )

    table = Table(title=tr("Vérification de bout en bout", "End-to-end check"), show_lines=False)
    for col in (tr("Fournisseur", "Provider"), tr("Langue", "Lang"), "Pattern", "", tr("Durée", "Time"), "Notes"):
        table.add_column(col)
    for r in results:
        name = t(PATTERNS[r.pattern].NAME)
        table.add_row(r.provider, r.lang, name, r.status, f"{r.seconds:.1f} s", "; ".join(r.notes))
    for name, reason in skipped:
        table.add_row(name, "", "", SKIP, "", reason)
    console.print()
    console.print(table)

    failed = sum(r.status == FAIL for r in results)
    warned = sum(r.status == WARN for r in results)
    passed = sum(r.status == PASS for r in results)
    console.print(
        tr(
            f"\n{passed} réussi(s), {warned} avertissement(s), {failed} échec(s), {len(skipped)} fournisseur(s) ignoré(s).",
            f"\n{passed} passed, {warned} warning(s), {failed} failed, {len(skipped)} provider(s) skipped.",
        )
    )
    if not results:
        console.print(tr("Aucun fournisseur testé.", "No provider was tested."))
        return 1
    return 1 if failed else 0
