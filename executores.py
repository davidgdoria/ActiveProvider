import json
import os
import resource
import shutil
import subprocess
import sys
import tempfile
from abc import ABC, abstractmethod

TEMPO_LIMITE_S = 5
MEMORIA_LIMITE_BYTES = 256 * 1024 * 1024

_HARNESS_PYTHON = r"""
import io, json, sys
dados = json.load(sys.stdin)
saida = sys.stdout
sys.stdout = io.StringIO()
ns = {}
try:
    exec(compile(dados["codigo"], "<solucao>", "exec"), ns)
except BaseException as e:
    saida.write(json.dumps({"erro": f"{type(e).__name__}: {e}"}))
    sys.exit(0)
funcao = ns.get(dados["nome_funcao"])
if not callable(funcao):
    saida.write(json.dumps({"erro": f"Função {dados['nome_funcao']} não definida"}))
    sys.exit(0)
resultados = []
for caso in dados["casos"]:
    try:
        obtido = funcao(*caso.get("argumentos", []))
        resultados.append({"obtido": obtido, "passou": obtido == caso.get("esperado")})
    except BaseException as e:
        resultados.append({"erro": f"{type(e).__name__}: {e}", "passou": False})
saida.write(json.dumps({"resultados": resultados}, default=repr))
"""

_HARNESS_JAVASCRIPT = r"""
const dados = JSON.parse(require("fs").readFileSync(0, "utf8"));
const escrever = (o) => process.stdout.write(JSON.stringify(o));
console.log = () => {};
let funcao;
try {
  funcao = new Function(dados.codigo + `\nreturn typeof ${dados.nome_funcao} === "function" ? ${dados.nome_funcao} : undefined;`)();
} catch (e) {
  escrever({ erro: `${e.name}: ${e.message}` });
  process.exit(0);
}
if (typeof funcao !== "function") {
  escrever({ erro: `Função ${dados.nome_funcao} não definida` });
  process.exit(0);
}
const resultados = dados.casos.map((caso) => {
  try {
    const obtido = funcao(...(caso.argumentos || []));
    return { obtido, passou: JSON.stringify(obtido) === JSON.stringify(caso.esperado) };
  } catch (e) {
    return { erro: `${e.name}: ${e.message}`, passou: false };
  }
});
escrever({ resultados });
"""


class LinguagemIndisponivel(Exception):
    """Raised when the runtime for a language is not installed on the server."""


def _limitar_recursos() -> None:
    """Apply CPU, memory and file-size limits to the child process (Linux)."""
    resource.setrlimit(resource.RLIMIT_CPU, (TEMPO_LIMITE_S, TEMPO_LIMITE_S))
    resource.setrlimit(resource.RLIMIT_AS, (MEMORIA_LIMITE_BYTES, MEMORIA_LIMITE_BYTES))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))


class Executor(ABC):
    """Product: runs a student's function against test cases."""

    linguagem: str

    def executar(self, codigo: str, nome_funcao: str, casos: list[dict]) -> dict:
        """Run the code in an isolated process and return its results or an error."""
        comando = self._comando()
        entrada = json.dumps({"codigo": codigo, "nome_funcao": nome_funcao, "casos": casos})
        with tempfile.TemporaryDirectory() as pasta:
            try:
                proc = subprocess.run(
                    comando,
                    input=entrada,
                    capture_output=True,
                    text=True,
                    timeout=TEMPO_LIMITE_S,
                    cwd=pasta,
                    env={"PATH": os.environ.get("PATH", "")},
                    preexec_fn=_limitar_recursos,
                )
            except subprocess.TimeoutExpired:
                return {"erro": f"Tempo-limite de {TEMPO_LIMITE_S} s excedido"}
        if proc.returncode < 0:
            return {"erro": "Execução terminada: limite de tempo de CPU ou de memória excedido"}
        try:
            return json.loads(proc.stdout)
        except json.JSONDecodeError:
            detalhe = proc.stderr.strip().splitlines()[-1:] or ["sem saída"]
            return {"erro": f"Execução interrompida: {detalhe[0]}"}

    @abstractmethod
    def _comando(self) -> list[str]:
        """Return the command line that runs this language's test harness."""


class ExecutorPython(Executor):
    linguagem = "python"

    def _comando(self) -> list[str]:
        return [sys.executable, "-I", "-c", _HARNESS_PYTHON]


class ExecutorJavaScript(Executor):
    linguagem = "javascript"

    def _comando(self) -> list[str]:
        node = shutil.which("node")
        if node is None:
            raise LinguagemIndisponivel("O servidor não tem Node.js instalado")
        return [node, "-e", _HARNESS_JAVASCRIPT]
