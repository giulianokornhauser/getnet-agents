import hashlib
import re
from urllib.parse import urljoin, urldefrag

import httpx
import trafilatura
from bs4 import BeautifulSoup

from app.llm import embed
from app.rag.store import get_collection

BASE = "https://www.getnet.net"
SEEDS = [
    f"{BASE}/en",
    f"{BASE}/br/get-ajuda/",
    f"{BASE}/br/get-ajuda/antecipacao-de-vendas",
    f"{BASE}/br/get-ajuda/erros-na-maquininha",
    f"{BASE}/br/get-ajuda/pix",
    f"{BASE}/br/get-ajuda/taxas",
    f"{BASE}/br/get-ajuda/receba-ja",
    f"{BASE}/br/get-ajuda/configuracoes",
    f"{BASE}/br/nossas-solucoes/pagamentos-presenciais/maquininhas-pessoa-juridica",
    f"{BASE}/br/nossas-solucoes/pagamentos-presenciais/pix",
    f"{BASE}/br/nossas-solucoes/solucoes-financeiras/crediario",
    f"{BASE}/br/get-ajuda/gestao-de-venda",
]
ALLOW = re.compile(r"/br/(nossas-solucoes|get-ajuda)/")
MAX_PAGES = 60

CHUNK_SIZE = 600
OVERLAP = 80
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; GetnetChallengeBot/1.0)"}


def get_html(url: str) -> str:
    r = httpx.get(url, headers=HEADERS, timeout=30, follow_redirects=True)
    r.raise_for_status()
    return r.text


def sitemap_urls() -> list[str]:
    try:
        xml = get_html(f"{BASE}/sitemap.xml")
    except Exception:
        return []
    return [u for u in re.findall(r"<loc>(.*?)</loc>", xml) if ALLOW.search(u)]


def discover(seeds: list[str], max_pages: int = MAX_PAGES) -> list[str]:
    found = list(dict.fromkeys(seeds + sitemap_urls()))
    queue = list(found)
    while queue and len(found) < max_pages:
        url = queue.pop(0)
        try:
            soup = BeautifulSoup(get_html(url), "html.parser")
        except Exception:
            continue
        for a in soup.find_all("a", href=True):
            link, _ = urldefrag(urljoin(url, a["href"]))
            if link.startswith(BASE) and ALLOW.search(link) and link not in found:
                found.append(link)
                queue.append(link)
    return found[:max_pages]


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = OVERLAP) -> list[str]:
    chunks, start = [], 0
    while start < len(text):
        chunks.append(text[start:start + size])
        start += size - overlap
    return [c.strip() for c in chunks if len(c.strip()) > 50]


def fetch(url: str) -> str:
    return trafilatura.extract(get_html(url), include_links=False) or ""


def ingest(urls: list[str] | None = None) -> int:
    urls = urls or discover(SEEDS)
    print(f"{len(urls)} URLs para ingerir")
    col = get_collection()
    total = 0
    for url in urls:
        try:
            text = fetch(url)
        except Exception as e:
            print(f"[AVISO] falha em {url}: {e}")
            continue
        chunks = chunk_text(text)
        if not chunks:
            print(f"[AVISO] sem conteúdo útil em {url}")
            continue
        ids = [hashlib.md5(f"{url}-{i}".encode()).hexdigest() for i in range(len(chunks))]
        col.upsert(
            ids=ids,
            documents=chunks,
            embeddings=embed(chunks),
            metadatas=[{"source": url, "section": url.rstrip("/").split("/")[-1]}] * len(chunks),
        )
        total += len(chunks)
        print(f"[OK] {url}: {len(chunks)} chunks")
    return total


if __name__ == "__main__":
    print("Total de chunks:", ingest())