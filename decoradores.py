import hashlib
import json
import threading
import time
from collections import OrderedDict

from executores import Executor

MAX_CODIGO_CARACTERES = 20_000
MAX_CASOS = 50


class ExecutorDecorator(Executor):
    """Decorator: wraps another executor and forwards the calls to it."""

    def __init__(self, componente: Executor) -> None:
        self._componente = componente

    @property
    def linguagem(self) -> str:
        return self._componente.linguagem

    def executar(self, codigo: str, nome_funcao: str, casos: list[dict]) -> dict:
        return self._componente.executar(codigo, nome_funcao, casos)


class ExecutorComValidacao(ExecutorDecorator):
    """ConcreteDecorator: rejects oversized input before any process is started."""

    def executar(self, codigo: str, nome_funcao: str, casos: list[dict]) -> dict:
        if len(codigo) > MAX_CODIGO_CARACTERES:
            return {"erro": f"Código demasiado longo (máximo {MAX_CODIGO_CARACTERES} caracteres)"}
        if not casos:
            return {"erro": "Não há casos de teste para executar"}
        if len(casos) > MAX_CASOS:
            return {"erro": f"Demasiados casos de teste (máximo {MAX_CASOS})"}
        return super().executar(codigo, nome_funcao, casos)


class CacheResultados:
    """Bounded LRU store shared by every cache decorator, safe across threads."""

    def __init__(self, capacidade: int = 128) -> None:
        self._capacidade = capacidade
        self._entradas: OrderedDict[str, dict] = OrderedDict()
        self._trinco = threading.Lock()

    def obter(self, chave: str) -> dict | None:
        with self._trinco:
            if chave not in self._entradas:
                return None
            self._entradas.move_to_end(chave)
            return self._entradas[chave]

    def guardar(self, chave: str, valor: dict) -> None:
        with self._trinco:
            self._entradas[chave] = valor
            self._entradas.move_to_end(chave)
            while len(self._entradas) > self._capacidade:
                self._entradas.popitem(last=False)


class ExecutorComCache(ExecutorDecorator):
    """ConcreteDecorator: reuses the result of an identical earlier run."""

    def __init__(self, componente: Executor, cache: CacheResultados) -> None:
        super().__init__(componente)
        self._cache = cache

    def executar(self, codigo: str, nome_funcao: str, casos: list[dict]) -> dict:
        chave = self._chave(codigo, nome_funcao, casos)
        guardado = self._cache.obter(chave)
        if guardado is not None:
            return {**guardado, "em_cache": True}
        saida = super().executar(codigo, nome_funcao, casos)
        if "erro" not in saida:
            self._cache.guardar(chave, saida)
        return {**saida, "em_cache": False}

    def _chave(self, codigo: str, nome_funcao: str, casos: list[dict]) -> str:
        """Hash of everything that determines the result, language included."""
        texto = json.dumps([self.linguagem, codigo, nome_funcao, casos], sort_keys=True, default=repr)
        return hashlib.sha256(texto.encode()).hexdigest()


class ExecutorComMedicao(ExecutorDecorator):
    """ConcreteDecorator: adds the wall-clock duration of the run to the result."""

    def executar(self, codigo: str, nome_funcao: str, casos: list[dict]) -> dict:
        inicio = time.perf_counter()
        saida = super().executar(codigo, nome_funcao, casos)
        return {**saida, "duracao_ms": round((time.perf_counter() - inicio) * 1000)}
