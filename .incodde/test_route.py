"""Offline regression tests. No remote model calls or account access."""
import importlib.util
import io
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("project_route", Path(__file__).with_name("route.py"))
route = importlib.util.module_from_spec(spec)
spec.loader.exec_module(route)


class Routing(unittest.TestCase):
    def test_examples(self):
        for prompt, expected in [
            ("Traduza o aviso", route.LUNA), ("List source files", route.LUNA),
            ("Localizar un archivo", route.LUNA), ("Ajustar filtros do painel", route.SOL),
            ("Buscar e corrigir o erro", route.SOL), ("Analise a captura de tela", route.TERRA),
            ("Interpretar gráfico", route.TERRA), ("Rever arquitetura", route.ASTRA),
            ("Resuma o cálculo do ponto de equilíbrio", route.ASTRA),
            ("Corrigir IVA", route.ASTRA), ("Revisar permisos", route.ASTRA),
            ("Check cross-service authentication", route.ASTRA),
            ("screenshot of production incident", route.ASTRA),
            ("resuma " + "item " * 40, route.SOL)
        ]:
            with self.subTest(prompt=prompt):
                self.assertEqual(route.recommend(prompt), expected)

    def test_fallback(self):
        self.assertIsNone(route.select(route.ASTRA, {route.LUNA, route.SOL}))
        self.assertEqual(route.select(route.ASTRA, {"gpt-6.2-astra"}), "gpt-6.2-astra")
        self.assertEqual(route.select(route.LUNA, {route.SOL}), route.SOL)

    def test_preview_stays_offline(self):
        with patch("sys.argv", ["route", "List files"]), patch("sys.stdout", new_callable=io.StringIO) as out, \
                patch.object(route, "catalog") as catalog, patch.object(route.subprocess, "call") as call:
            route.main()
            self.assertIn(route.LUNA, out.getvalue())
            catalog.assert_not_called()
            call.assert_not_called()

    def test_launch(self):
        task = "--help $(echo example)"
        with patch("sys.argv", ["route", "--start", "--", task]), patch("sys.stdout", io.StringIO()), \
                patch.object(route, "catalog", return_value={route.SOL}), \
                patch.object(route.subprocess, "call", return_value=7) as call, \
                self.assertRaises(SystemExit) as exc:
            route.main()
        self.assertEqual(exc.exception.code, 7)
        call.assert_called_once_with(["codex", "-m", route.SOL, "--", task], cwd=route.ROOT)

    def test_missing_model(self):
        with patch("sys.argv", ["route", "--start", "produção"]), patch("sys.stdout", io.StringIO()), \
                patch("sys.stderr", io.StringIO()), patch.object(route, "catalog", return_value=set()), \
                patch.object(route.subprocess, "call") as call, self.assertRaises(SystemExit) as exc:
            route.main()
        self.assertEqual(exc.exception.code, 2)
        call.assert_not_called()


if __name__ == "__main__":
    unittest.main()
