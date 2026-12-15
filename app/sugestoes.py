"""Sugestão de classificação a partir do histórico já classificado.

Tudo é regra e contagem, nada de palpite: cada sugestão vem com o motivo, e quando o
histórico é contraditório o motor prefere não sugerir nada. Só olha para lançamentos
do mesmo tipo (receita ou despesa).

Ordem das regras, da mais específica para a menos específica:
1. a mesma descrição, ignorando números e datas;
2. o mesmo CPF/CNPJ que aparece no texto;
3. palavras que quase sempre levam à mesma classificação.
"""
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field

RE_CNPJ = re.compile(r"(?<!\d)(\d{2})\.?(\d{3})\.?(\d{3})[\s/]?(\d{4})-?(\d{2})(?!\d)")
RE_CPF_COMPLETO = re.compile(r"(?<!\d)(\d{3})\.(\d{3})\.(\d{3})-(\d{2})(?!\d)")
RE_CPF_MASCARADO = re.compile(r"\*{3}\.?(\d{3})\.?(\d{3})-?\*{2}")
RE_DATA = re.compile(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b")

MIN_EXEMPLOS_PARA_PALAVRAS = 10  # com histórico pequeno, palavras soltas enganam
MIN_OCORRENCIAS_PALAVRA = 3
PUREZA_PALAVRA = 0.9  # a palavra precisa levar à mesma classificação em 90% dos casos
MAX_FREQUENCIA_PALAVRA = 0.5  # palavras presentes em mais da metade do histórico não informam nada


@dataclass(frozen=True)
class Exemplo:
    tipo: str  # "receita" ou "despesa"
    texto: str
    categoria_id: int


@dataclass(frozen=True)
class Sugestao:
    categoria_id: int | None  # None quando o histórico é contraditório
    confianca: str  # "alta", "media", "baixa" ou "nenhuma"
    motivo: str
    ambigua: bool = False


def montar_texto(fornecedor: str | None, historico: str | None, descricao: str | None) -> str:
    return " ".join(parte for parte in (fornecedor, historico, descricao) if parte)


def extrair_documento(texto: str) -> str | None:
    """CPF ou CNPJ do texto. O CPF mascarado (***.123.456-**) e o completo geram a mesma chave."""
    achado = RE_CNPJ.search(texto)
    if achado:
        return "cnpj:" + "".join(achado.groups())
    achado = RE_CPF_MASCARADO.search(texto)
    if achado:
        return "cpf:" + "".join(achado.groups())
    achado = RE_CPF_COMPLETO.search(texto)
    if achado:
        digitos = "".join(achado.groups())
        return "cpf:" + digitos[3:9]  # o miolo, que é a parte que o banco deixa visível
    return None


def normalizar(texto: str) -> str:
    """Minúsculas, sem acento, sem CPF/CNPJ, datas, números e pontuação."""
    texto = RE_CNPJ.sub(" ", texto)
    texto = RE_CPF_MASCARADO.sub(" ", texto)
    texto = RE_CPF_COMPLETO.sub(" ", texto)
    texto = RE_DATA.sub(" ", texto)
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii").lower()
    texto = re.sub(r"[^a-z\s]", " ", texto)
    return " ".join(p for p in texto.split() if len(p) >= 2)


def _palavras(normalizado: str) -> set[str]:
    return {p for p in normalizado.split() if len(p) >= 4}


@dataclass
class _Modelo:
    total: int = 0
    por_texto: dict[str, Counter] = field(default_factory=lambda: defaultdict(Counter))
    por_documento: dict[str, Counter] = field(default_factory=lambda: defaultdict(Counter))
    por_palavra: dict[str, Counter] = field(default_factory=lambda: defaultdict(Counter))


class Motor:
    def __init__(self, exemplos: list[Exemplo]):
        self._modelos: dict[str, _Modelo] = defaultdict(_Modelo)
        for exemplo in exemplos:
            modelo = self._modelos[exemplo.tipo]
            normalizado = normalizar(exemplo.texto)
            documento = extrair_documento(exemplo.texto)

            modelo.total += 1
            if normalizado:
                modelo.por_texto[normalizado][exemplo.categoria_id] += 1
            if documento:
                modelo.por_documento[documento][exemplo.categoria_id] += 1
            for palavra in _palavras(normalizado):
                modelo.por_palavra[palavra][exemplo.categoria_id] += 1

    def sugerir(self, tipo: str, texto: str) -> Sugestao | None:
        """Devolve a sugestão, uma "não sei" (ambigua=True) ou None quando não há nenhuma pista."""
        modelo = self._modelos.get(tipo)
        if modelo is None or modelo.total == 0:
            return None

        normalizado = normalizar(texto)
        documento = extrair_documento(texto)

        # 1) Mesma descrição: a regra mais específica. Se ela se contradiz, para por aqui.
        if normalizado and normalizado in modelo.por_texto:
            contagem = modelo.por_texto[normalizado]
            if len(contagem) > 1:
                return Sugestao(
                    None, "nenhuma", "A mesma descrição já foi classificada de formas diferentes.", True
                )
            categoria, vezes = contagem.most_common(1)[0]
            confianca = "alta" if vezes >= 2 else "media"
            return Sugestao(categoria, confianca, f"Mesma descrição já classificada {vezes} vez(es).")

        contradicao: str | None = None

        # 2) Mesmo CPF/CNPJ
        if documento and documento in modelo.por_documento:
            contagem = modelo.por_documento[documento]
            if len(contagem) == 1:
                categoria, vezes = contagem.most_common(1)[0]
                confianca = "alta" if vezes >= 3 else "media"
                return Sugestao(categoria, confianca, f"Mesmo CPF/CNPJ já classificado {vezes} vez(es).")
            contradicao = "O mesmo CPF/CNPJ já foi classificado de formas diferentes."

        # 3) Palavras que quase sempre levam à mesma classificação
        if modelo.total >= MIN_EXEMPLOS_PARA_PALAVRAS:
            fortes: dict[str, int] = {}  # palavra -> categoria
            for palavra in _palavras(normalizado):
                contagem = modelo.por_palavra.get(palavra)
                if not contagem:
                    continue
                presencas = sum(contagem.values())
                if presencas < MIN_OCORRENCIAS_PALAVRA:
                    continue
                if presencas / modelo.total > MAX_FREQUENCIA_PALAVRA:
                    continue
                categoria, vezes = contagem.most_common(1)[0]
                if vezes / presencas >= PUREZA_PALAVRA:
                    fortes[palavra] = categoria

            categorias = set(fortes.values())
            if len(categorias) == 1:
                palavra = max(fortes, key=lambda p: sum(modelo.por_palavra[p].values()))
                return Sugestao(
                    categorias.pop(), "baixa", f'A palavra "{palavra}" quase sempre leva a essa classificação.'
                )
            if len(categorias) > 1:
                contradicao = contradicao or "Palavras do texto apontam para classificações diferentes."

        if contradicao:
            return Sugestao(None, "nenhuma", contradicao, True)
        return None
