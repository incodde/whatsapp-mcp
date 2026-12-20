"""Recommend locally. Only --start launches a new interactive Codex session."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
ASTRA = "gpt-6.3-astra"
SOL = "gpt-6.2-sol"
LUNA = "gpt-6-luna"
TERRA = "gpt-6.1-terra"

# Prefer risk over short wording. Unknown tasks take the general route.
CRITICAL = (
    r"arquite\w*|architect\w*|migr\w*|inciden\w*|producao|produccion|production|"
    r"deploy\w*|rollback|autentica\w*|authori\w*|auth\w*|autoriza\w*|permis\w*|"
    r"security|segur\w*|credencia\w*|tokens? de acesso|tenant\w*|acesso\w*|access|"
    r"pagament\w*|pago\w*|payment\w*|billing|fatura\w*|factura\w*|fiscal\w*|iva|"
    r"marge\w*|margin\w*|custos?|costes?|break even|ponto de equilibrio|punto de equilibrio|"
    r"multi\w*|entre (?:lojas|servicos|sistemas|projetos|tiendas)|cross service|"
    r"todos (?:os |los )?pro[jy]e\w*|delete|apagar|excluir|borrar|destruct\w*"
)
VISUAL = r"screenshot\w*|captura\w*|print da tela|foto\w*|imagem|image\w*|visual|grafico\w*|charts?"
ROUTINE = r"tradu\w*|translat\w*|resum\w*|summari\w*|liste?|listar|locali[sz]\w*|find|busca\w*|typos?|ortogra\w*"
CHANGE = r"implement\w*|refator\w*|refactor\w*|alter\w*|edit\w*|modifi\w*|corr\w*|fix|debug\w*|cri\w*|creat\w*|add|integr\w*"


def recommend(task):
    plain = unicodedata.normalize("NFKD", task.casefold())
    clean = "".join(c for c in plain if not unicodedata.combining(c))
    words = " ".join(re.findall(r"[a-z0-9]+", clean))

    def has(pattern):
        return re.search(r"\b(?:" + pattern + r")\b", words)

    if has(CRITICAL):
        return ASTRA
    if has(VISUAL):
        return TERRA
    if len(words.split()) <= 35 and has(ROUTINE) and not has(CHANGE):
        return LUNA
    return SOL


def catalog():
    """Best effort. A CLI catalog cannot attest to billing or entitlements."""
    try:
        result = subprocess.run(["codex", "debug", "models"], cwd=ROOT, timeout=10,
                                check=True, capture_output=True, text=True)
        models = json.loads(result.stdout)["models"]
        return {m["slug"] for m in models if m.get("visibility", "list") == "list"}
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError, AttributeError):
        return set()


def select(preferred, available):
    if preferred == ASTRA:
        options = [ASTRA, "gpt-6.2-astra", "gpt-6-astra"]
    else:
        options = [preferred, SOL, "gpt-6.1-sol"]
    return next((model for model in options if model in available), None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", action="store_true", help="Launch once with local CLI settings")
    parser.add_argument("task", help="One short task without secrets")
    args = parser.parse_args()
    task = args.task.strip()
    if not task:
        parser.error("Provide a task")
    preferred = recommend(task)
    print("Recommended:", preferred, flush=True)
    if not args.start:
        return
    selected = select(preferred, catalog())
    if not selected:
        parser.error("No compatible model confirmed. Check /model in Codex.")
    print("Requesting:", selected, flush=True)
    # Pass the task as a single positional argument. Keep approvals and sandbox intact.
    raise SystemExit(subprocess.call(["codex", "-m", selected, "--", task], cwd=ROOT))


if __name__ == "__main__":
    main()
