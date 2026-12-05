import re
from abc import ABC, abstractmethod

from executores import Executor, ExecutorJavaScript, ExecutorPython

_IDENTIFICADOR = re.compile(r"^[A-Za-z_$][A-Za-z0-9_$]*$")


class Avaliador(ABC):
    """Creator: evaluates code against tests without knowing the concrete executor."""

    @abstractmethod
    def criar_executor(self) -> Executor:
        """Factory method: return the executor for this evaluator's language."""

    def validar_testes(self, nome_funcao: str, solucao: str, testes: list[dict]) -> dict:
        """Run the teacher's solution against the tests and build a report."""
        if not _IDENTIFICADOR.match(nome_funcao):
            raise ValueError("nome_funcao não é um identificador válido")
        executor = self.criar_executor()
        saida = executor.executar(solucao, nome_funcao, testes)
        relatorio = {"linguagem": executor.linguagem, "total": len(testes), "passados": 0}
        if "erro" in saida:
            return {**relatorio, "erro": saida["erro"], "resultados": []}
        resultados = []
        for teste, res in zip(testes, saida["resultados"]):
            resultados.append({
                "descricao": teste.get("descricao", ""),
                "esperado": teste.get("esperado"),
                **res,
            })
        relatorio["passados"] = sum(1 for r in resultados if r["passou"])
        return {**relatorio, "resultados": resultados}


class AvaliadorPython(Avaliador):
    def criar_executor(self) -> Executor:
        return ExecutorPython()


class AvaliadorJavaScript(Avaliador):
    def criar_executor(self) -> Executor:
        return ExecutorJavaScript()


_AVALIADORES = {"python": AvaliadorPython, "javascript": AvaliadorJavaScript}


def avaliador_para(linguagem: str) -> Avaliador:
    """Return the concrete creator for the language chosen in the configuration."""
    try:
        return _AVALIADORES[linguagem]()
    except KeyError:
        raise ValueError(f"Linguagem não suportada: {linguagem}") from None
