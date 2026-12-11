"""Testes da configuração da orquestração.

Garantem que o Coordenador e os subagentes estão coerentes entre si:
todo agente listado no CLAUDE.md da raiz existe, tem regras próprias,
um subagente registrado e a regra de prévia antes de gravar.
Rodar: python -m unittest discover -s tests
"""
import os
import re
import unittest

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def ler(caminho):
    with open(os.path.join(RAIZ, caminho), encoding="utf-8") as f:
        return f.read()


def agentes_do_coordenador():
    """Lê a tabela 'Agentes disponíveis' do CLAUDE.md da raiz: (pasta, subagente)."""
    linhas = re.findall(r"^\|[^|]+\|\s*`(agentes/[^`]+)/`\s*\|\s*`([^`]+)`\s*\|", ler("CLAUDE.md"), re.M)
    return linhas


def frontmatter(texto):
    bloco = re.match(r"^---\n(.*?)\n---", texto, re.S)
    if not bloco:
        return {}
    return dict(re.findall(r"^(\w+):\s*(.+)$", bloco.group(1), re.M))


class TestEstruturaDaOrquestracao(unittest.TestCase):
    def setUp(self):
        self.agentes = agentes_do_coordenador()

    def test_coordenador_lista_agentes(self):
        self.assertGreaterEqual(len(self.agentes), 2)

    def test_cada_agente_tem_pasta_e_regras(self):
        for pasta, _ in self.agentes:
            with self.subTest(pasta=pasta):
                self.assertTrue(os.path.isfile(os.path.join(RAIZ, pasta, "CLAUDE.md")))

    def test_cada_agente_tem_subagente_registrado(self):
        for _, nome in self.agentes:
            with self.subTest(subagente=nome):
                meta = frontmatter(ler(f".claude/agents/{nome}.md"))
                self.assertEqual(meta.get("name"), nome)
                self.assertTrue(meta.get("description"))
                self.assertTrue(meta.get("tools"))

    def test_subagente_aponta_para_as_proprias_regras(self):
        for pasta, nome in self.agentes:
            with self.subTest(subagente=nome):
                self.assertIn(f"{pasta}/CLAUDE.md", ler(f".claude/agents/{nome}.md"))

    def test_subagente_exige_previa_antes_de_gravar(self):
        for _, nome in self.agentes:
            with self.subTest(subagente=nome):
                self.assertIn("prévia", ler(f".claude/agents/{nome}.md").lower())

    def test_nenhum_subagente_orfao(self):
        registrados = {n for _, n in self.agentes}
        arquivos = {f[:-3] for f in os.listdir(os.path.join(RAIZ, ".claude/agents")) if f.endswith(".md")}
        self.assertEqual(arquivos, registrados)

    def test_agentes_de_dados_so_leem_e_rodam_scripts(self):
        """Estoque e Financeiro não editam arquivos: só gravam pelos scripts, com --confirmar."""
        for nome in ("estoque", "financeiro"):
            with self.subTest(subagente=nome):
                tools = {t.strip() for t in frontmatter(ler(f".claude/agents/{nome}.md"))["tools"].split(",")}
                self.assertNotIn("Write", tools)
                self.assertNotIn("Edit", tools)

    def test_dados_fora_do_git(self):
        self.assertIn("dados/", ler(".gitignore"))


if __name__ == "__main__":
    unittest.main()
