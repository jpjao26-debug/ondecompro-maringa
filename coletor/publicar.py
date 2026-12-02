"""Publica o app no GitHub Pages e guarda o histórico no repositório.

- O histórico de preços (dados/historico_precos.json) e a leitura dos encartes
  (dados/cache_encartes.json) vão para a branch principal — assim o outro PC
  continua de onde este parou.
- O app (pasta site/) vai para a branch gh-pages, sempre substituída pela versão
  do dia (não acumula arquivos velhos).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .comum import RAIZ, hoje, log

# campos do feed que mudam a cada coleta mesmo sem nenhum preço novo
_CAMPOS_HORA = ("atualizado",)


def git(*args, cwd=RAIZ, checar=True):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if checar and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} falhou:\n{r.stdout}\n{r.stderr}")
    return r


def guardar_historico():
    arquivos = [f for f in ("dados/historico_precos.json", "dados/cache_encartes.json", "dados/resumos.json", "dados/relatorio_coleta.json") if (RAIZ / f).exists()]
    if not arquivos:
        return
    git("add", *arquivos)
    if git("diff", "--cached", "--quiet", checar=False).returncode == 0:
        log("Histórico: nada novo para guardar")
        return
    git("commit", "-m", f"Preços de {hoje()}")
    if git("push", checar=False).returncode != 0:
        git("pull", "--rebase", "--autostash")
        git("push")
    log("Histórico guardado no GitHub")


def _remoto():
    """Endereço do repositório. Na nuvem (GitHub Actions) usa a senha temporária da própria execução."""
    token, repo = os.getenv("GITHUB_TOKEN"), os.getenv("GITHUB_REPOSITORY")
    if token and repo:
        return f"https://x-access-token:{token}@github.com/{repo}.git"
    return git("remote", "get-url", "origin").stdout.strip()


def _feed_sem_hora(texto):
    try:
        d = json.loads(texto)
    except ValueError:
        return texto
    for k in _CAMPOS_HORA:
        d.pop(k, None)
    return json.dumps(d, sort_keys=True, ensure_ascii=False)


def _mudou(destino, remoto):
    """Compara o app novo com o que está publicado. Só a hora do feed mudar não conta."""
    git("init", "-q", cwd=destino)
    if git("fetch", "-q", "--depth", "1", remoto, "gh-pages", cwd=destino, checar=False).returncode != 0:
        return True  # ainda não há nada publicado
    git("add", "-A", cwd=destino)
    nomes = git("diff", "--cached", "--name-only", "FETCH_HEAD", cwd=destino).stdout.split()
    if not nomes:
        return False
    if nomes == ["dados/feed.json"]:
        antigo = git("show", "FETCH_HEAD:dados/feed.json", cwd=destino, checar=False).stdout
        novo = (destino / "dados" / "feed.json").read_text(encoding="utf-8")
        return _feed_sem_hora(antigo) != _feed_sem_hora(novo)
    return True


def publicar_site(sempre=False):
    remoto = _remoto()
    with tempfile.TemporaryDirectory() as tmp:
        destino = Path(tmp) / "site"
        # fotos dos posts do Conde (Instagram) não vão mais para o app
        shutil.copytree(RAIZ / "site", destino, ignore=shutil.ignore_patterns("encartes_conde"))
        (destino / ".nojekyll").write_text("")
        if not sempre and not _mudou(destino, remoto):
            log("App: nenhum preço mudou desde a última publicação, nada para publicar")
            return
        shutil.rmtree(destino / ".git", ignore_errors=True)
        git("init", "-q", cwd=destino)
        git("checkout", "-q", "-b", "gh-pages", cwd=destino)
        git("config", "user.name", "robo-ondecompro", cwd=destino)
        git("config", "user.email", "robo@ondecompro.local", cwd=destino)
        git("add", "-A", cwd=destino)
        git("commit", "-q", "-m", f"App atualizado em {hoje()}", cwd=destino)
        git("push", "--force", remoto, "gh-pages", cwd=destino)
    log("App publicado no GitHub Pages")


def main():
    try:
        guardar_historico()
        # no PC (bat "publicar") publica sempre; na nuvem só quando algo mudou
        publicar_site(sempre=not os.getenv("GITHUB_ACTIONS"))
    except Exception as e:
        log(f"Falha ao publicar: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
